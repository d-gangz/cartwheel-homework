"""Build a static, read-only viewer for the HW5 reference bundle.

Reads (never writes) the 100 reference conversations and the course labels:
  reference/hw3/traces/support_traces.json
  reference/hw3/scenarios/support_scenarios.jsonl
  analysis/state_hw5/patterns.json
  analysis/state_hw5/labels/uninformative_response.jsonl
Writes: notes/hw5/reference_viewer.html (self-contained; open it in a browser).

Run: uv run python notes/hw5/build_reference_viewer.py
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from analysis.helpers.normalization import normalize_trace
from analysis.review_app.data import _system_prompt, _turn

REPO = Path(__file__).resolve().parents[2]
TRACES = REPO / "reference/hw3/traces/support_traces.json"
SCENARIOS = REPO / "reference/hw3/scenarios/support_scenarios.jsonl"
PATTERNS = REPO / "analysis/state_hw5/patterns.json"
LABELS = REPO / "analysis/state_hw5/labels/uninformative_response.jsonl"
OUT = Path(__file__).with_name("reference_viewer.html")
TEMPLATE = Path(__file__).with_name("reference_viewer_template.html")


def _mark_stopped(trace: dict, turn: dict, errors: dict[str, str]) -> dict:
    """If the user got no reply (empty trace output), say so and show the error.

    `_turn` treats the last model text as the reply; with no trace output
    that text was only a plan, so relabel it as model text. The course
    normalizer drops error fields, so `errors` comes from the raw export.
    """
    if not trace.get("output"):
        for item in turn["items"]:
            if item["kind"] == "reply":
                item["kind"] = "thinking"
        turn["stopped"] = errors.get(trace["trace_id"], "no output")
    return turn


def build() -> dict:
    mode = json.loads(PATTERNS.read_text())["modes"][0]
    labels: dict[str, int] = {}
    for line in LABELS.read_text().splitlines():
        row = json.loads(line)
        if not row.get("superseded_by"):
            labels[row["trace_id"]] = int(row["label"])  # HW4 convention: 1 = failure present
    scenarios = {s["id"]: s for s in map(json.loads, SCENARIOS.read_text().splitlines())}
    raw_traces = json.loads(TRACES.read_text())["traces"]
    errors = {}
    for t in raw_traces:
        msgs = [o.get("statusMessage") for o in t.get("observations", [])
                if o.get("level") == "ERROR" and o.get("statusMessage")]
        if msgs:
            errors[t["id"]] = msgs[-1]
    traces = [normalize_trace(t) for t in raw_traces]

    groups: dict[str, list[dict]] = defaultdict(list)
    for t in traces:
        groups[t["meta"].get("session_id") or t["meta"]["scenario_id"]].append(t)

    positives = set(mode.get("positive_trace_ids", []))
    close_negs = set(mode.get("close_negative_trace_ids", []))
    conversations = []
    for group in groups.values():
        group.sort(key=lambda t: t.get("timestamp") or "")
        first = group[0]
        sid = first["meta"]["scenario_id"]
        sc = scenarios.get(sid, {})
        tup = sc.get("tuple", {})
        raw = labels.get(first["trace_id"])
        conversations.append(
            {
                "id": first["trace_id"],
                "scenario_id": sid,
                "role": first["meta"].get("role") or tup.get("role"),
                "intent": tup.get("intent"),
                "dimensions": {k: v for k, v in tup.items() if k not in {"role", "intent"}},
                "group": sc.get("scenario_group"),
                "expected": sc.get("expected"),
                "system_prompt": _system_prompt(first["observations"]),
                "turns": [_mark_stopped(t, _turn(t), errors) for t in group],
                # HW5 convention: Pass = failure absent (raw 0), Fail = failure present (raw 1).
                "verdict": None if raw is None else ("Fail" if raw == 1 else "Pass"),
                "example": "positive" if first["trace_id"] in positives
                else "close negative" if first["trace_id"] in close_negs else None,
            }
        )
    conversations.sort(key=lambda c: int(c["scenario_id"].split("-")[-1]) if c["scenario_id"].split("-")[-1].isdigit() else 0)
    reading = Path(__file__).with_name("reading_set.json")
    reading_ids = json.loads(reading.read_text())["ids"] if reading.exists() else []
    return {"mode": mode, "conversations": conversations, "reading_set": reading_ids}


def main() -> None:
    data = build()
    html = TEMPLATE.read_text().replace("/*DATA*/null", json.dumps(data).replace("</", "<\\/"))
    OUT.write_text(html)
    convs = data["conversations"]
    v = [c["verdict"] for c in convs]
    print(f"wrote {OUT.relative_to(REPO)}: {len(convs)} conversations, "
          f"{v.count('Fail')} Fail, {v.count('Pass')} Pass, {v.count(None)} unlabeled")


if __name__ == "__main__":
    main()
