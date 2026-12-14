"""HW3 Part C: select the 50 monitoring scenarios for HW7 (offline, no model).

Student decisions (Q63, Q64):
- Stratified random sample: the strata are scenario_group x role, and each stratum gets
  the same share of the 50 as it has in the 250 (largest-remainder rounding). Inside a
  stratum the records are chosen at random. HW7's 20% random sample then still
  estimates the failure rate of the full workload.
- If a draw breaks a coverage rule, try the next seed and record the seed that was used.
  No record is picked by hand.

Usage: uv run python notes/hw3/select_monitoring.py
Output: scenarios/monitoring_scenarios.jsonl (the full records, unchanged).
"""
from __future__ import annotations

import json
import random
from collections import Counter, defaultdict

N = 50
SRC = "scenarios/support_scenarios.jsonl"
OUT = "scenarios/monitoring_scenarios.jsonl"
FIRST_SEED = 2026


def allocate(sizes: dict, n: int) -> dict:
    """Proportional shares with largest-remainder rounding (the shares add up to n)."""
    total = sum(sizes.values())
    exact = {k: n * v / total for k, v in sizes.items()}
    out = {k: int(x) for k, x in exact.items()}
    for k in sorted(exact, key=lambda k: exact[k] - out[k], reverse=True)[: n - sum(out.values())]:
        out[k] += 1
    return out


def coverage_problems(sel: list[dict]) -> list[str]:
    """hw3.md: both groups and all three roles. Also enough records for HW7's risk groups."""
    t = [s["tuple"] for s in sel]
    probs = []
    if {s["scenario_group"] for s in sel} != {"coverage", "challenge"}:
        probs.append("both groups")
    if {x["role"] for x in t} != {"shopper", "merchant", "support"}:
        probs.append("all three roles")
    if len({x["intent"] for x in t}) < 8:
        probs.append("every intent")
    if sum(x["turn_count"] > 1 for x in t) < 10:
        probs.append("at least 10 multi-turn (risk group multi_turn)")
    if sum(x["intent"] in ("refund", "cancellation") for x in t) < 10:
        probs.append("at least 10 refund/cancellation (risk group write_action)")
    if sum(x["intent"] == "policy_question" for x in t) < 3:
        probs.append("at least 3 policy questions (risk group policy_lookup)")
    return probs


def main() -> None:
    rows = [json.loads(line) for line in open(SRC)]
    strata = defaultdict(list)
    for r in rows:
        strata[(r["scenario_group"], r["tuple"]["role"])].append(r)
    shares = allocate({k: len(v) for k, v in strata.items()}, N)
    for seed in range(FIRST_SEED, FIRST_SEED + 100):
        rng = random.Random(seed)
        sel = [r for k in sorted(strata) for r in rng.sample(strata[k], shares[k])]
        problems = coverage_problems(sel)
        print(f"seed {seed}: {'ok' if not problems else 'rejected, missing ' + '; '.join(problems)}")
        if not problems:
            break
    else:
        raise SystemExit("no seed in 100 tries met the coverage rules")
    sel.sort(key=lambda r: r["id"])
    open(OUT, "w").write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in sel))
    print(f"wrote {OUT}: {len(sel)} scenarios (seed {seed})")
    print("strata (all 250 -> selected):")
    for k in sorted(strata):
        print(f"  {k[0]:9} {k[1]:8} {len(strata[k]):4} -> {shares[k]}")
    t = [r["tuple"] for r in sel]
    print("intents", dict(sorted(Counter(x["intent"] for x in t).items())))
    print("turns  ", dict(sorted(Counter(x["turn_count"] for x in t).items())))
    print("damaged", sum(bool(r["data_quality_case_id"]) for r in sel))


if __name__ == "__main__":
    main()
