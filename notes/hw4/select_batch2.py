"""HW4 batch 2: 30 conversations across one dimension, user role (10 shopper / 10 merchant / 10 support).

Run from the repository root:  uv run python notes/hw4/select_batch2.py

- Dimension chosen by the student before seeing batch 2 (Q77): user role.
- Pool: the 250 final HW3 conversations minus every conversation already in an earlier batch.
- Per role: 10 uniform random picks, seed SEED. The read order is shuffled across roles.
- No outcome or failure signal is used.

Writes analysis/state/sample_manifest.json (adds or replaces the "batch 2" entry).
"""

from __future__ import annotations

import json
import random
from collections import Counter
from datetime import datetime, timezone

from analysis.helpers import _state

SEED = 4102
PER_ROLE = 10
ROLES = ("shopper", "merchant", "support")
NAME = "batch 2"

export = json.load(open("traces/support_traces.json"))["traces"]
first_turn: dict[str, tuple[str, str, str]] = {}  # scenario_id -> (timestamp, trace id, role)
for t in export:
    md = t.get("metadata") or {}
    attrs = md.get("attributes") if isinstance(md.get("attributes"), dict) else {}
    sid = md.get("cartwheel.scenario_id") or attrs.get("cartwheel.scenario_id")
    role = md.get("cartwheel.user_role") or attrs.get("cartwheel.user_role")
    if not str(sid).startswith("support-"):
        continue
    if sid not in first_turn or t["timestamp"] < first_turn[sid][0]:
        first_turn[sid] = (t["timestamp"], t["id"], role)
assert len(first_turn) == 250, len(first_turn)

path = _state.state_path("sample_manifest.json")
manifest = _state.read_json(path, default={}) or {}
earlier = [b for b in manifest.get("batches", []) if b["name"] != NAME]
used = {p["trace_id"] for b in earlier for p in b["picks"]}

rng = random.Random(SEED)
picks = []
for role in ROLES:
    pool = sorted(sid for sid, (_, tid, r) in first_turn.items() if r == role and tid not in used)
    for sid in rng.sample(pool, PER_ROLE):
        picks.append({"trace_id": first_turn[sid][1], "scenario_id": sid, "method": "role",
                      "reason": f"uniform random pick within role {role} (pool {len(pool)})"})
rng.shuffle(picks)

batch = {
    "name": NAME,
    "method": f"30 across one dimension, user role: {PER_ROLE} uniform random per role from conversations "
              f"not in earlier batches (seed {SEED}); read order shuffled",
    "selected_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "seed": SEED,
    "dimension": "role",
    "picks": picks,
}
manifest["batches"] = earlier + [batch]
_state.write_json(path, manifest)

print(f"wrote {path}: {len(picks)} picks, {len({p['trace_id'] for p in picks})} distinct,",
      f"overlap with earlier batches: {len(used & {p['trace_id'] for p in picks})}")
print(Counter(first_turn[p["scenario_id"]][2] for p in picks))
for p in picks:
    print(p["scenario_id"], p["reason"])
