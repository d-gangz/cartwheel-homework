"""HW4 Part D search for additional instances of J allowed_action_not_taken (Q109).

Run from the repository root:  uv run --env-file .env python notes/hw4/select_search_j.py

- Filter (a retrieval signal, not a label): the answer key expects a refund or a cancel
  (refund_issued*, refund_queued_for_human_approval, order_cancelled), but the agent never called
  the matching tool (issue_refund / cancel_order).
- Pool: the 250 final HW3 conversations minus every conversation in an earlier batch.
- 8 uniform random picks (seed SEED). Some may be close negatives (for example, the user never
  confirmed, or the order was not eligible after all).
- Each pick is saved as a pending suggestion; the app hides the mode until the student codes it (Q72).

Writes analysis/state/sample_manifest.json ("search J") and analysis/state/suggestions.json.
"""

from __future__ import annotations

import random
from datetime import datetime, timezone

from analysis.helpers import _state
from analysis.review_app import data as review_data

SEED = 4105
NAME = "search J"
MODE = "allowed_action_not_taken"
K = 8
DESC = "answer key expects a refund or cancel, but issue_refund / cancel_order was never called"
EXPECT = (("refund_issued", "issue_refund"), ("refund_queued", "issue_refund"), ("order_cancelled", "cancel_order"))


def keep(c):
    out = (c["scenario"].get("expected") or {}).get("outcome") or ""
    names = {it["name"] for t in c["turns"] for it in t["items"] if it["kind"] == "tool"}
    return any(out.startswith(o) and tool not in names for o, tool in EXPECT)


convs = review_data.build("langfuse")["conversations"]
assert len(convs) == 250, len(convs)

mpath = _state.state_path("sample_manifest.json")
manifest = _state.read_json(mpath, default={}) or {}
earlier = [b for b in manifest.get("batches", []) if b["name"] != NAME]
used = {p["trace_id"] for b in earlier for p in b["picks"]}

all_hits = [c for c in convs if keep(c)]
pool = sorted((c for c in all_hits if c["id"] not in used), key=lambda c: c["scenario_id"])
chosen = random.Random(SEED).sample(pool, min(K, len(pool)))
picks = [{"trace_id": c["id"], "scenario_id": c["scenario_id"], "method": "depth_search",
          "search_mode": MODE, "reason": f"search for {MODE}: {DESC} (pool {len(pool)}, random pick)"}
         for c in chosen]

now = datetime.now(timezone.utc).isoformat(timespec="seconds")
manifest["batches"] = earlier + [{
    "name": NAME,
    "method": f"Part D search for additional instances of {MODE} (Q109): filter \"{DESC}\" "
              f"(retrieval signal, not a label); {K} uniform random from unreviewed hits (seed {SEED})",
    "selected_at": now,
    "seed": SEED,
    "searches": [{"mode": MODE, "filter": DESC, "picks": K, "hits_all_250": len(all_hits), "pool_unreviewed": len(pool)}],
    "picks": picks,
}]
_state.write_json(mpath, manifest)

spath = _state.state_path("suggestions.json")
suggestions = [s for s in (_state.read_json(spath, default=[]) or []) if s.get("batch") != NAME]
for p in picks:
    suggestions.append({
        "id": f"sj-{p['scenario_id'][-4:]}",
        "trace_id": p["trace_id"],
        "scenario_id": p["scenario_id"],
        "mode": MODE,
        "reason": f"Retrieved by the filter \"{DESC}\". This is a retrieval signal only: check whether the mode is really present.",
        "source": "agent depth search (deterministic filter)",
        "batch": NAME,
        "status": "pending",
        "created_at": now,
    })
_state.write_json(spath, suggestions)

print(f"hits {len(all_hits)} of 250, unreviewed pool {len(pool)} -> {' '.join(c['scenario_id'][-4:] for c in chosen)}")
