"""Join the plan (tuple + answer key) with the generated messages (HW3, SKILL Step 6).

Input:  a plan JSON (notes/hw3/pilot_plan.json) and the generated folder
        (notes/hw3/generated/<id>.json, written by generate_messages.py).
Output: one JSONL line per scenario in the course format, e.g.
        scenarios/pilot_scenarios.jsonl. No model calls.

The script stops (exit 1) when a generated file is missing, when its tuple no
longer matches the plan, or when the code check flagged a problem. It also
checks openings that repeat across scenarios (SKILL critic: "conversations
that share a template opening"): more than MAX_SHARED_OPENING is an error.

Usage:
  uv run python notes/hw3/assemble.py notes/hw3/pilot_plan.json scenarios/pilot_scenarios.jsonl
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent
OPENING_WORDS = 3  # openings that share this many first words are compared
MAX_SHARED_OPENING = 3  # student decision (Q44): more than this many is an error


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("output")
    ap.add_argument("--generated", default=str(HERE / "generated"))
    args = ap.parse_args()

    plan = json.load(open(args.plan))
    gen_dir = Path(args.generated)
    errors, lines = [], []
    for s in plan:
        path = gen_dir / f"{s['id']}.json"
        if not path.exists():
            errors.append(f"{s['id']}: no generated messages ({path})")
            continue
        g = json.load(open(path))
        if g["tuple"] != s["tuple"]:
            errors.append(f"{s['id']}: the plan changed after generation; regenerate with --force")
            continue
        if g["code_problems"]:
            errors.append(f"{s['id']}: code check problems: {g['code_problems']}")
            continue
        lines.append({
            "id": s["id"],
            "scenario_group": s["scenario_group"],
            "data_quality_case_id": s["data_quality_case_id"],
            "tuple": s["tuple"],
            "opening_message": g["final"]["opening_message"],
            "followups": g["final"]["followups"],
            "expected": s["expected"],
            "user_brief": s["user_visible"],  # for human review only; the runner ignores it
        })

    for e in errors:
        print("ERROR", e)
    if errors:
        return 1

    Path(args.output).write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in lines))
    print(f"wrote {args.output}: {len(lines)} scenarios")

    starts = defaultdict(list)
    for x in lines:
        for i, msg in enumerate([x["opening_message"], *x["followups"]]):
            key = " ".join(msg.lower().replace(",", "").split()[:OPENING_WORDS])
            starts[key].append(x["id"][-4:] + ("" if i == 0 else f".f{i}"))
    repeats = {k: v for k, v in starts.items() if len(v) > 1}
    print(f"repeated first {OPENING_WORDS} words:",
          "; ".join(f"'{k}' x{len(v)}" for k, v in sorted(repeats.items(), key=lambda kv: -len(kv[1]))) or "none")
    too_many = {k: v for k, v in starts.items() if len([i for i in v if "." not in i]) > MAX_SHARED_OPENING}
    for k, v in too_many.items():
        print(f"ERROR opening '{k}' starts {len(v)} messages (max {MAX_SHARED_OPENING}): {', '.join(v)}")
    return 1 if too_many else 0


if __name__ == "__main__":
    sys.exit(main())
