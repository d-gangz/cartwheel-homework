"""HW5: judge inputs, label split, judge runs and metrics for `uninformative_response`.

HW5 state lives in `analysis/state_hw5/` (decision Q130), so the HW4 state in
`analysis/state/` stays unchanged. This module sets the two environment variables the
course helpers read, unless you set them yourself:

    CARTWHEEL_ANALYSIS_STATE      = analysis/state_hw5
    CARTWHEEL_JUDGE_TRACE_SOURCE  = analysis/state_hw5/hw5_trace_inputs.json

Part B:
    uv run python -m analysis.run_judges prepare   # write the judge inputs
    uv run python -m analysis.run_judges split     # split the labels (run once)

Part C (calls the judge model; paid):
    uv run python -m analysis.run_judges dev analysis/prompts/uninformative_response-v0.txt

Part D (freezes the judge, then calls the judge model on test; paid, one-way):
    uv run python -m analysis.run_judges test uninformative_response-v1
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

from analysis.helpers import judge_alignment, register_judge, run_judge, split_labels  # noqa: E402
from analysis.helpers import _state  # noqa: E402
from analysis.helpers.tools import _prompt_hash  # noqa: E402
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


JUDGE_MODEL = "gpt-4o-mini"  # handout: the same model for development and test
REPORT = REPO / "analysis/report"


def _existing_judge_id(mode: str, prompt_text: str, model: str) -> str | None:
    """The judge ID already registered for this exact prompt and model, if any.

    A rerun after an interruption must reuse that ID (handout: do not call
    register_judge again), so the cached predictions are kept and nothing is paid twice.
    """
    history = _state.read_json(_state.state_path("judges", f"_history_{mode}.json"),
                               default={"versions": []})
    wanted = _prompt_hash(prompt_text, model)
    for version in history["versions"]:
        if version["prompt_hash"] == wanted:
            return version["judge_id"]
    return None


def run_development(mode: str, prompt_path: str | Path) -> dict:
    """Register the prompt (once), run it on the dev traces, and save the dev metrics.

    Calls the live judge model (one call per dev trace not yet cached).
    Writes analysis/report/dev-<judge_id>.json and returns the metrics.
    """
    from dotenv import load_dotenv
    load_dotenv(REPO / ".env")  # OPENAI_API_KEY stays in .env; never printed

    prompt_path = Path(prompt_path)
    prompt_text = prompt_path.read_text(encoding="utf-8")
    judge_id = _existing_judge_id(mode, prompt_text, JUDGE_MODEL)
    if judge_id is None:
        judge_id = register_judge(mode=mode, prompt_text=prompt_text,
                                  judge_model=JUDGE_MODEL)["judge_id"]
    run_judge(judge_id, split="dev", batch_size=10)
    development = judge_alignment(judge_id, split="dev")

    report = {
        "judge_id": judge_id,
        "mode": mode,
        "prompt_path": str(prompt_path.resolve().relative_to(REPO)),
        "prompt_hash": _prompt_hash(prompt_text, JUDGE_MODEL),
        "judge_model": JUDGE_MODEL,
        "split": "dev",
        "class_counts": {"pass": development["tp"] + development["fn"],
                         "fail": development["tn"] + development["fp"]},
        **development,
    }
    REPORT.mkdir(parents=True, exist_ok=True)
    (REPORT / f"dev-{judge_id}.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def run_test(judge_id: str) -> dict:
    """Part D: freeze the selected judge (once), run it on the test traces, and save the metrics.

    Calls the live judge model (one call per test trace not yet cached). Freezing is one-way;
    after an interruption, call run_test again: a frozen judge is not frozen again, and cached
    test predictions are reused. Writes analysis/report/test-<judge_id>.json.
    """
    from dotenv import load_dotenv
    load_dotenv(REPO / ".env")  # OPENAI_API_KEY stays in .env; never printed
    from analysis.helpers import freeze_judge
    from analysis.helpers import guards
    from analysis.helpers.tools import _load_judge

    judge = _load_judge(judge_id)
    if not guards.is_frozen(judge):
        judge = freeze_judge(judge_id)  # once, for the selected version
    run_judge(judge_id, split="test", batch_size=10)
    test = judge_alignment(judge_id, split="test")

    report = {
        "judge_id": judge_id,
        "mode": judge.get("mode", MODE),
        "prompt_hash": judge.get("prompt_hash"),
        "judge_model": judge.get("judge_model", JUDGE_MODEL),
        "split": "test",
        "frozen_at": judge.get("frozen_at"),
        "class_counts": {"pass": test["tp"] + test["fn"], "fail": test["tn"] + test["fp"]},
        **test,
    }
    REPORT.mkdir(parents=True, exist_ok=True)
    (REPORT / f"test-{judge_id}.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "prepare":
        recs = prepare_inputs()
        print(f"wrote {len(recs)} records to {INPUTS.relative_to(REPO)}")
    elif cmd == "split":
        splits = split_data()
        print({k: len(v) for k, v in splits.items()})
    elif cmd == "dev":
        # uv run python -m analysis.run_judges dev analysis/prompts/uninformative_response-v0.txt
        r = run_development(MODE, sys.argv[2])
        print(f"{r['judge_id']}: TPR {r['tpr']} {r['tpr_interval']}, TNR {r['tnr']} {r['tnr_interval']}, "
              f"{len(r['disagreements'])} disagreements -> analysis/report/dev-{r['judge_id']}.json")
    elif cmd == "test":
        # uv run python -m analysis.run_judges test uninformative_response-v1
        r = run_test(sys.argv[2])
        print(f"{r['judge_id']} (frozen {r['frozen_at']}): TPR {r['tpr']} {r['tpr_interval']}, "
              f"TNR {r['tnr']} {r['tnr_interval']}, class counts {r['class_counts']} "
              f"-> analysis/report/test-{r['judge_id']}.json")
    else:
        print(__doc__)
