"""Monitor one failure mode over one period of Langfuse traces.

    uv run python -m monitoring.run --period before --dry-run   # free: select only
    uv run python -m monitoring.run --period before             # PAID: calls the judge

Steps: fetch the period, check it, build one record per conversation, select the
random sample and the risk groups, judge the union once, save the verdicts of the
two selections separately. 1 means the failure is present, 0 means it is absent.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from analysis.helpers import langfuse_io
from analysis.helpers.normalization import normalize_trace
from analysis.review_app.data import _parts_text
from monitoring.run_judges import judge_sample, load_monitoring_judge
from monitoring.sample import DEFAULT_RISK_GROUPS, select_traces
from replay.rollout import judge_trace_text

REPO = Path(__file__).resolve().parents[1]
CONFIG = REPO / "monitoring" / "config.json"
SCENARIOS = REPO / "scenarios" / "monitoring_scenarios.jsonl"
OUTPUT = REPO / "monitoring" / "output"  # local only, ignored by git


def scenario_ids(path: Path = SCENARIOS) -> set[str]:
    """The scenario IDs that every comparison period must contain."""
    return {json.loads(line)["id"] for line in path.read_text().splitlines() if line.strip()}


def fetch_period(start: str, end: str, ids: set[str]) -> list[dict[str, Any]]:
    """Return the normalized traces of the given scenarios between two UTC times."""
    client = langfuse_io._client()
    window = {
        "from_timestamp": datetime.fromisoformat(start.replace("Z", "+00:00")),
        "to_timestamp": datetime.fromisoformat(end.replace("Z", "+00:00")),
    }
    found: list[str] = []
    page = 1
    while True:
        response = client.api.trace.list(page=page, limit=100, **window)
        for trace in response.data:
            attributes = (trace.metadata or {}).get("attributes") or {}
            if attributes.get("cartwheel.scenario_id") in ids:
                found.append(trace.id)
        if page >= response.meta.total_pages:
            break
        page += 1
    # The list response has no tool results, so read each complete trace.
    with ThreadPoolExecutor(max_workers=8) as pool:
        return list(pool.map(lambda i: normalize_trace(client.api.trace.get(i)), found))


def validate_period(traces: list[dict[str, Any]], ids: set[str], model: str) -> None:
    """Reject a period that is incomplete, mixes retries, or uses another model."""
    sessions: dict[str, set[str]] = defaultdict(set)
    for trace in traces:
        sessions[trace["meta"]["scenario_id"]].add(trace["meta"].get("session_id"))
    missing = sorted(ids - set(sessions))
    if missing:
        raise ValueError(f"{len(missing)} scenario IDs are missing, e.g. {missing[:5]}")
    retried = sorted(s for s, found in sessions.items() if len(found) > 1)
    if retried:
        raise ValueError(f"the period combines separate runs of {retried[:5]}")
    # Langfuse stores the dated name, e.g. gpt-4o-mini-2024-07-18.
    expected = re.compile(re.escape(model) + r"(-\d{4}-\d{2}-\d{2})?")
    for trace in traces:
        models = trace["models"]
        if not models or not all(expected.fullmatch(m) for m in models):
            raise ValueError(f"trace {trace['id']} uses {models or 'no model'}, not {model}")


def _turn(trace: dict[str, Any]) -> dict[str, Any]:
    """One trace as one turn: user message, tool calls with results, reply."""
    tools = sorted(
        (o for o in trace["observations"] if o["type"] == "TOOL"),
        key=lambda o: o["start_time"] or "",
    )
    return {
        "user": _parts_text(trace["input"]),
        "tool_calls": [
            {"name": o["name"], "args": o["input"], "result": o["output"]} for o in tools
        ],
        "reply": _parts_text(trace["output"]),
    }


def build_conversations(
    traces: list[dict[str, Any]], group_by: str = "scenario_id"
) -> list[dict[str, Any]]:
    """Combine the ordered traces of each conversation into one record.

    The text has the same format that this judge read in Homework 6. It holds the
    turns and the tool evidence, and no labels or scenario metadata. The records are
    sorted by ID. The IDs are random, so each period gets its own random sample.
    """
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for trace in traces:
        groups[trace["meta"][group_by]].append(trace)
    records = []
    for key, group in groups.items():
        group.sort(key=lambda t: t["timestamp"])
        turns = [_turn(trace) for trace in group]
        records.append(
            {
                "id": group[-1]["id"],  # the final trace receives the scores
                group_by: key,
                "text": judge_trace_text({"turns": turns}),
                "tools": sorted({c["name"] for t in turns for c in t["tool_calls"]}),
                "turn_count": len(turns),
            }
        )
    return sorted(records, key=lambda record: record["id"])


def split_verdicts(
    plan: dict[str, Any], verdicts: dict[str, int]
) -> tuple[dict[str, int], dict[str, int]]:
    """Return the verdicts of the random sample and of the risk groups."""
    sample = {t["id"]: verdicts[t["id"]] for t in plan["random"]}
    risk = {t["id"]: verdicts[t["id"]] for g in plan["risk_groups"].values() for t in g}
    return sample, risk


def main() -> None:
    parser = argparse.ArgumentParser(description="Monitor one failure mode.")
    parser.add_argument("--period", required=True, help="a period label in config.json")
    parser.add_argument("--dry-run", action="store_true", help="select only; no judge call")
    args = parser.parse_args()

    load_dotenv(REPO / ".env")
    config = json.loads(CONFIG.read_text())
    periods = {p["label"]: p for p in config["periods"]}
    if args.period not in periods:
        parser.error(f"unknown period {args.period!r}; choose from {sorted(periods)}")
    period = periods[args.period]
    judge = load_monitoring_judge(config["judge_id"])
    if judge["mode"] != config["judge_mode"]:
        raise ValueError(f"judge {config['judge_id']} measures {judge['mode']}")

    ids = scenario_ids()
    traces = fetch_period(period["from"], period["to"], ids)
    validate_period(traces, ids, config["model"])
    conversations = build_conversations(traces)
    groups = {name: DEFAULT_RISK_GROUPS[name] for name in config["risk_groups"]}
    plan = select_traces(conversations, config["random_rate"], groups)

    print(f"Period {args.period}: {len(traces)} traces, {len(conversations)} conversations")
    print(f"Random sample: {len(plan['random'])}")
    for name, group in plan["risk_groups"].items():
        print(f"Risk group {name}: {len(group)}")
    print(f"Judge calls: {len(plan['to_judge'])} with {judge['model']}", flush=True)

    result: dict[str, Any] = {
        "period": args.period,
        "judge_id": config["judge_id"],
        "model": config["model"],
        "trace_count": len(traces),
        "conversation_count": len(conversations),
        "scenarios": {t["id"]: t["scenario_id"] for t in plan["to_judge"]},
        "random": [t["id"] for t in plan["random"]],
        "risk_groups": {n: [t["id"] for t in g] for n, g in plan["risk_groups"].items()},
    }
    OUTPUT.mkdir(exist_ok=True)
    if args.dry_run:
        path = OUTPUT / f"{args.period}-selection.json"
    else:
        path = OUTPUT / f"{args.period}-verdicts.json"
        verdicts = judge_sample(config["judge_id"], plan["to_judge"])
        result["random_verdicts"], result["risk_verdicts"] = split_verdicts(plan, verdicts)
    path.write_text(json.dumps(result, indent=2) + "\n")
    print(f"Saved {path.relative_to(REPO)}")


if __name__ == "__main__":
    main()
