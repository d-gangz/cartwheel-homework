"""Pick the student's HW5 reading set: 50 reference conversations, 25 Pass + 25 Fail.

Purpose: the student reads these in the viewer, writes why each label is Pass or
Fail, and the Part A rules are extracted from those reasons.

Method (seed 5101, repeatable):
- Exclude conversations already read (full-019, full-028).
- Per class, spread the picks over the intents: shuffle each intent's pool, then
  take one from each intent in turn until the class quota is met.
- Shuffle the final 50 so Pass and Fail are mixed in reading order.

Writes notes/hw5/reading_set.json (read by build_reference_viewer.py).
Run: uv run python notes/hw5/select_reading_set.py
"""

from __future__ import annotations

import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from build_reference_viewer import build  # noqa: E402

SEED = 5101
PER_CLASS = 25
ALREADY_READ = {"full-019", "full-028"}
OUT = Path(__file__).with_name("reading_set.json")


def pick(convs: list[dict], quota: int, rng: random.Random) -> list[dict]:
    pools: dict[str, list[dict]] = defaultdict(list)
    for c in convs:
        pools[c["intent"]].append(c)
    for pool in pools.values():
        rng.shuffle(pool)
    intents = sorted(pools)
    chosen: list[dict] = []
    while len(chosen) < quota and any(pools.values()):
        for intent in intents:
            if pools[intent] and len(chosen) < quota:
                chosen.append(pools[intent].pop())
    return chosen


def main() -> None:
    rng = random.Random(SEED)
    convs = [c for c in build()["conversations"] if c["scenario_id"] not in ALREADY_READ]
    chosen = []
    for verdict in ("Pass", "Fail"):
        chosen += pick([c for c in convs if c["verdict"] == verdict], PER_CLASS, rng)
    rng.shuffle(chosen)
    OUT.write_text(json.dumps({
        "seed": SEED,
        "method": "25 Pass + 25 Fail, spread over intents (round-robin), order shuffled; "
                  "excludes full-019 and full-028 (already read)",
        "ids": [c["id"] for c in chosen],
        "scenario_ids": [c["scenario_id"] for c in chosen],
    }, indent=2))
    print("verdicts:", dict(Counter(c["verdict"] for c in chosen)))
    print("intent x verdict:", dict(Counter((c["intent"], c["verdict"]) for c in chosen)))
    print("order:", " ".join(c["scenario_id"] for c in chosen))


if __name__ == "__main__":
    main()
