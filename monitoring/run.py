"""Monitor one failure mode over one period of Langfuse traces.

    uv run python -m monitoring.run --period before --dry-run   # free: select only
    uv run python -m monitoring.run --period before             # PAID: calls the judge
    uv run python -m monitoring.run --period before --reuse-verdicts  # free: saved verdicts
    uv run python -m monitoring.run --last-hours 24             # PAID: the daily form

Steps: fetch the period, check it, build one record per conversation, select the
random sample and the risk groups, judge the union once, correct the failure rate of
the random sample, write the scores to Langfuse, update the history and the chart.
1 means the failure is present, 0 means it is absent.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

from dotenv import load_dotenv

from analysis.helpers import langfuse_io
from analysis.helpers.normalization import normalize_trace
from analysis.review_app.data import _parts_text
from monitoring.chart import prevalence_chart
from monitoring.correct import corrected_mode_prevalence
from monitoring.run_judges import judge_sample, judge_test_data, load_monitoring_judge
from monitoring.sample import DEFAULT_RISK_GROUPS, select_traces
from monitoring.write_scores import build_score_records, post_scores
from replay.rollout import judge_trace_text

REPO = Path(__file__).resolve().parents[1]
CONFIG = REPO / "monitoring" / "config.json"
SCENARIOS = REPO / "scenarios" / "monitoring_scenarios.jsonl"
OUTPUT = REPO / "monitoring" / "output"  # local only, ignored by git
HISTORY = REPO / "monitoring" / "history.jsonl"
CHART = REPO / "monitoring" / "prevalence.svg"


def scenario_ids(path: Path = SCENARIOS) -> set[str]:
    """The scenario IDs that every comparison period must contain."""
    return {json.loads(line)["id"] for line in path.read_text().splitlines() if line.strip()}


def utc(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def fetch_traces(
    start: datetime, end: datetime, keep: Callable[[dict[str, Any]], bool]
) -> list[dict[str, Any]]:
    """Return the normalized traces between two times whose attributes pass ``keep``."""
    client = langfuse_io._client()
    window = {"from_timestamp": start, "to_timestamp": end}
    found: list[str] = []
    page = 1
    while True:
        response = client.api.trace.list(page=page, limit=100, **window)
        for trace in response.data:
            attributes = (trace.metadata or {}).get("attributes") or {}
            if keep(attributes):
                found.append(trace.id)
        if page >= response.meta.total_pages:
            break
        page += 1
    # The list response has no tool results, so read each complete trace.
    with ThreadPoolExecutor(max_workers=8) as pool:
        return list(pool.map(lambda i: normalize_trace(client.api.trace.get(i)), found))


def uses_model(trace: dict[str, Any], model: str) -> bool:
    """Langfuse stores the dated name, e.g. gpt-4o-mini-2024-07-18."""
    expected = re.compile(re.escape(model) + r"(-\d{4}-\d{2}-\d{2})?")
    return bool(trace["models"]) and all(expected.fullmatch(m) for m in trace["models"])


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
    for trace in traces:
        if not uses_model(trace, model):
            raise ValueError(
                f"trace {trace['id']} uses {trace['models'] or 'no model'}, not {model}"
            )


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


def history_record(result: dict[str, Any], estimate: dict[str, Any]) -> dict[str, Any]:
    return {
        "label": result["period"],
        "judge_id": result["judge_id"],
        "model": result["model"],
        "trace_count": result["trace_count"],
        "conversation_count": result["conversation_count"],
        "random_count": len(result["random_verdicts"]),
        "risk_count": len(result["risk_verdicts"]),
        "risk_flagged": sum(result["risk_verdicts"].values()),
        **estimate,
    }


def update_history(record: dict[str, Any], labels: list[str]) -> list[dict[str, Any]]:
    """Replace the line of this period, and keep the lines in the order of ``labels``."""
    lines = HISTORY.read_text().splitlines() if HISTORY.exists() else []
    records = {r["label"]: r for r in (json.loads(line) for line in lines if line.strip())}
    records[record["label"]] = record
    ordered = [records[label] for label in labels if label in records]
    HISTORY.write_text("".join(json.dumps(r) + "\n" for r in ordered))
    return ordered


def select_period(
    config: dict[str, Any], label: str, traces: list[dict[str, Any]], group_by: str
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Build the conversations, select the ones to judge, and print the counts."""
    conversations = build_conversations(traces, group_by)
    groups = {name: DEFAULT_RISK_GROUPS[name] for name in config["risk_groups"]}
    plan = select_traces(conversations, config["random_rate"], groups)
    print(f"Period {label}: {len(traces)} traces, {len(conversations)} conversations")
    print(f"Random sample: {len(plan['random'])}")
    for name, group in plan["risk_groups"].items():
        print(f"Risk group {name}: {len(group)}")
    result = {
        "period": label,
        "judge_id": config["judge_id"],
        "model": config["model"],
        "trace_count": len(traces),
        "conversation_count": len(conversations),
        "random": [t["id"] for t in plan["random"]],
        "risk_groups": {n: [t["id"] for t in g] for n, g in plan["risk_groups"].items()},
        "conversations": {
            t["id"]: {group_by: t[group_by], "text": t["text"]} for t in plan["to_judge"]
        },
    }
    return plan, result


def report(config: dict[str, Any], result: dict[str, Any], in_history: bool) -> None:
    """Estimate the failure rate, write the scores, and update the history and chart."""
    mode = config["judge_mode"]
    labels, preds = judge_test_data(config["judge_id"])
    # Only the random sample estimates the rate. The risk groups are not random.
    estimate = corrected_mode_prevalence(
        list(result["random_verdicts"].values()), labels, preds
    )
    record = history_record(result, estimate)
    if in_history:
        order = [p["label"] for p in config["periods"]]
        svg = prevalence_chart(update_history(record, order), config["threshold"], mode)
        CHART.write_text(svg + "\n")
    print(json.dumps(record, indent=2))
    crossed = estimate["corrected"] > config["threshold"]
    print(f"Threshold {config['threshold']}: {'CROSSED, start error analysis' if crossed else 'not crossed'}")
    scores = build_score_records(
        mode, result["random_verdicts"], result["risk_verdicts"], estimate, result["period"]
    )
    print(f"Wrote {post_scores(scores, result['period'])} scores to Langfuse")


def main() -> None:
    parser = argparse.ArgumentParser(description="Monitor one failure mode.")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--period", help="a period label in config.json")
    source.add_argument("--last-hours", type=float, help="monitor the most recent hours")
    free = parser.add_mutually_exclusive_group()
    free.add_argument("--dry-run", action="store_true", help="select only; no judge call")
    free.add_argument(
        "--reuse-verdicts", action="store_true", help="use the saved verdicts; no judge call"
    )
    args = parser.parse_args()

    load_dotenv(REPO / ".env")
    config = json.loads(CONFIG.read_text())
    judge = load_monitoring_judge(config["judge_id"])
    if judge["mode"] != config["judge_mode"]:
        raise ValueError(f"judge {config['judge_id']} measures {judge['mode']}")
    OUTPUT.mkdir(exist_ok=True)

    now = datetime.now(timezone.utc)
    if args.period:
        periods = {p["label"]: p for p in config["periods"]}
        if args.period not in periods:
            parser.error(f"unknown period {args.period!r}; choose from {sorted(periods)}")
        label, group_by = args.period, "scenario_id"
    else:
        label, group_by = f"last-{args.last_hours:g}h-{now:%Y-%m-%d}", "session_id"
    saved = OUTPUT / f"{label}-verdicts.json"

    if args.reuse_verdicts:
        report(config, json.loads(saved.read_text()), in_history=bool(args.period))
        return

    if args.period:
        ids = scenario_ids()
        period = periods[label]
        traces = fetch_traces(
            utc(period["from"]),
            utc(period["to"]),
            lambda a: a.get("cartwheel.scenario_id") in ids,
        )
        validate_period(traces, ids, config["model"])
    else:
        found = fetch_traces(
            now - timedelta(hours=args.last_hours),
            now,
            lambda a: bool(a.get("cartwheel.session_id")),
        )
        traces = [t for t in found if uses_model(t, config["model"])]
        print(f"Skipped {len(found) - len(traces)} traces that use another model")
        if not traces:
            empty = {"period": label, "trace_count": 0, "conversation_count": 0}
            saved.write_text(json.dumps(empty, indent=2) + "\n")
            print("No eligible conversations; the judge was not called")
            return

    plan, result = select_period(config, label, traces, group_by)
    print(f"Judge calls: {len(plan['to_judge'])} with {judge['model']}", flush=True)
    if args.dry_run:
        (OUTPUT / f"{label}-selection.json").write_text(json.dumps(result, indent=2) + "\n")
        return
    verdicts = judge_sample(config["judge_id"], plan["to_judge"])
    result["random_verdicts"], result["risk_verdicts"] = split_verdicts(plan, verdicts)
    # Save before the next steps, so an error there does not need a new paid run.
    saved.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    report(config, result, in_history=bool(args.period))


if __name__ == "__main__":
    main()
