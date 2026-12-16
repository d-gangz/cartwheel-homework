"""HW5: judge inputs, label split, judge runs and metrics for `uninformative_response`.

HW5 state lives in `analysis/state_hw5/` (decision Q130), so the HW4 state in
`analysis/state/` stays unchanged. This module sets the two environment variables the
course helpers read, unless you set them yourself:

    CARTWHEEL_ANALYSIS_STATE      = analysis/state_hw5
    CARTWHEEL_JUDGE_TRACE_SOURCE  = analysis/state_hw5/hw5_trace_inputs.json

Part B:
    uv run python -m analysis.run_judges prepare   # write the judge inputs
    uv run python -m analysis.run_judges split     # split the labels (run once)
"""
from __future__ import annotations

import json
import os
import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
STATE = REPO / "analysis/state_hw5"
INPUTS = STATE / "hw5_trace_inputs.json"
os.environ.setdefault("CARTWHEEL_ANALYSIS_STATE", str(STATE))
os.environ.setdefault("CARTWHEEL_JUDGE_TRACE_SOURCE", str(INPUTS))

from analysis.helpers import split_labels  # noqa: E402
from analysis.helpers.normalization import normalize_trace  # noqa: E402
from analysis.review_app.data import _turn  # noqa: E402

MODE = "uninformative_response"
# The 100 conversations of the course HW3 reference run (labels refer to these traces).
RAW_TRACES = REPO / "reference/hw3/traces/support_traces.json"
LABELS = STATE / "hw5_labels" / f"{MODE}.jsonl"


def _conversations(raw_traces: list[dict]) -> list[list[dict]]:
    """Group the turn traces into conversations (by session), oldest turn first."""
    groups: dict[str, list[dict]] = defaultdict(list)
    for t in raw_traces:
        n = normalize_trace(t)
        groups[n["meta"].get("session_id") or n["meta"]["scenario_id"]].append(n)
    for g in groups.values():
        g.sort(key=lambda t: t.get("timestamp") or "")
    return list(groups.values())


def _stop_errors(raw_traces: list[dict]) -> dict[str, str]:
    """The error message of each trace that ended in an error (the normalizer drops it)."""
    errors = {}
    for t in raw_traces:
        msgs = [o.get("statusMessage") for o in t.get("observations", [])
                if o.get("level") == "ERROR" and o.get("statusMessage")]
        if msgs:
            errors[t["id"]] = msgs[-1]
    return errors


def _messages(turns: list[dict], errors: dict[str, str]) -> list[dict]:
    """The messages the judge reads for one conversation (decisions Q138, Q152).

    Kept: the user's role (one line), every user message, every tool call with its
    result (policy passages arrive as tool results), and each assistant reply that
    the user saw. Left out: the agent's system prompt, the agent's working notes
    before tool calls, scenario metadata, the answer key, labels and notes.
    """
    role = turns[0]["meta"].get("role") or "unknown"
    msgs = [{"role": "system", "content": f"User role: {role}"}]
    for t in turns:
        stopped = not t.get("output")
        for item in _turn(t)["items"]:
            kind = item["kind"]
            if kind == "user":
                msgs.append({"role": "user", "content": item["text"]})
            elif kind == "tool":
                call = f"{item['name']}({json.dumps(item.get('input'), ensure_ascii=False)})"
                result = json.dumps(item.get("output"), ensure_ascii=False)
                msgs.append({"role": "tool", "name": item["name"],
                             "content": f"{call} -> {result}"})
            elif kind == "reply" and not stopped:
                msgs.append({"role": "assistant", "content": item["text"]})
        if stopped:
            why = errors.get(t["trace_id"], "no output")
            msgs.append({"role": "assistant",
                         "content": f"[No reply was sent to the user. The agent stopped: {why}]"})
    return msgs


def prepare_inputs(path: Path = INPUTS) -> list[dict]:
    """Write one judge input per labeled conversation to `hw5_trace_inputs.json`.

    Each record is {"trace_id", "trace": [messages]}. The trace ID is the ID the label
    uses (the conversation's first turn); the judge never sees it.
    """
    raw = json.loads(RAW_TRACES.read_text())["traces"]
    errors = _stop_errors(raw)
    labeled = {json.loads(line)["trace_id"] for line in LABELS.read_text().splitlines() if line.strip()}
    records = []
    for turns in _conversations(raw):
        tid = turns[0]["trace_id"]
        if tid in labeled:
            records.append({"trace_id": tid, "trace": _messages(turns, errors)})
    missing = labeled - {r["trace_id"] for r in records}
    if missing:
        raise ValueError(f"{len(missing)} labels have no input record, e.g. {sorted(missing)[:3]}")
    path.write_text(json.dumps(records, ensure_ascii=False, indent=1))
    return records


def split_data(mode: str = MODE) -> dict[str, list[str]]:
    """Split the HW5 labels 20/40/40 (seed 7) over the conversations that have an input."""
    records = json.loads(INPUTS.read_text())
    return split_labels(
        mode,
        fractions=(0.20, 0.40, 0.40),
        seed=7,
        min_per_class=10,
        eligible_trace_ids=[record["trace_id"] for record in records],
    )


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "prepare":
        recs = prepare_inputs()
        print(f"wrote {len(recs)} records to {INPUTS.relative_to(REPO)}")
    elif cmd == "split":
        splits = split_data()
        print({k: len(v) for k, v in splits.items()})
    else:
        print(__doc__)
