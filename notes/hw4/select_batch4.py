"""HW4 batch 4: 15 uniform random conversations after the Part D taxonomy draft (stability check).

Run from the repository root:  uv run python notes/hw4/select_batch4.py

- Handout: "After drafting the taxonomy, review 15 additional uniformly sampled traces to check
  whether new modes continue to appear." Record how many show a previously unseen consequential mode.
- Pool: the 250 final HW3 conversations minus every conversation in an earlier batch or search.
- 15 uniform random picks, seed SEED. No outcome, role or failure signal is used.

Writes analysis/state/sample_manifest.json (adds or replaces the "batch 4" entry).
"""

from __future__ import annotations

import json
import random
from collections import Counter
from datetime import datetime, timezone

from analysis.helpers import _state

SEED = 4104
N = 15
NAME = "batch 4"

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

pool = sorted(sid for sid, (_, tid, _r) in first_turn.items() if tid not in used)
rng = random.Random(SEED)
picks = [{"trace_id": first_turn[sid][1], "scenario_id": sid, "method": "uniform",
          "reason": f"uniform random pick from unreviewed conversations (pool {len(pool)})"}
         for sid in rng.sample(pool, N)]

batch = {
    "name": NAME,
    "method": f"{N} uniform random from conversations not in earlier batches or searches, after the "
              f"Part D taxonomy draft; stability check for new modes (seed {SEED})",
    "selected_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "seed": SEED,
    "picks": picks,
}
manifest["batches"] = earlier + [batch]
_state.write_json(path, manifest)

print(f"wrote {path}: {len(picks)} picks from pool {len(pool)}, overlap with earlier: "
      f"{len(used & {p['trace_id'] for p in picks})}")
print(Counter(first_turn[p["scenario_id"]][2] for p in picks))
print(" ".join(p["scenario_id"][-4:] for p in picks))
