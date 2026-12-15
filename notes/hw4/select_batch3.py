"""HW4 batch 3: 25 conversations from depth searches for candidate modes (and close negatives).

Run from the repository root:  uv run --env-file .env python notes/hw4/select_batch3.py

- Pool: the 250 final HW3 conversations minus every conversation in an earlier batch.
- Each search is a simple filter on the trace (a retrieval signal, not a label). Within each
  filter's pool the picks are uniform random (seed SEED), so a pool also gives close negatives:
  traces that look like the mode but may not have it.
- Searches run smallest pool first, and a conversation is taken by one search only.
- Each pick is also saved as an agent suggestion (status "pending") in suggestions.json. The app
  shows it only after the student saves an open code for that conversation (Q72); the student
  then accepts or rejects it.

Writes analysis/state/sample_manifest.json ("batch 3") and analysis/state/suggestions.json.
"""

from __future__ import annotations

import random
from datetime import datetime, timezone

from analysis.helpers import _state
from analysis.review_app import data as review_data

SEED = 4103
NAME = "batch 3"
OVERRIDE_STORES = ("meridian", "juniper", "cascade audio", "northwind", "saltbox", "second stitch")
LOOKUPS = ("get_order", "find_order", "list_my_orders")


def tools(c):
    return [it for t in c["turns"] for it in t["items"] if it["kind"] == "tool"]


def user_text(c):
    return " ".join(it["text"] for t in c["turns"] for it in t["items"] if it["kind"] == "user").lower()


def write_before_lookup(c):
    names = [t["name"] for t in tools(c)]
    w = [i for i, n in enumerate(names) if n in ("issue_refund", "cancel_order")]
    return bool(w) and not any(n in LOOKUPS for n in names[: w[0]])


# (mode, picks, filter description, filter). Smallest pool first.
SEARCHES = [
    ("acts_before_verifying", 1, "a refund or cancel call before any order lookup", write_before_lookup),
    ("product_search_dead_end", 2, "search_products returned an error",
     lambda c: any(t["name"] == "search_products" and t["ok"] is False for t in tools(c))),
    ("permission_denied_mishandled", 4, "a tool returned permission_denied",
     lambda c: any(t["ok"] is False and (t["output"] or {}).get("error") == "permission_denied" for t in tools(c))),
    ("answer_not_looked_up", 3, "policy or dispute question with no search_help_center / get_policy call",
     lambda c: c["scenario"]["dimensions"].get("intent") in ("policy_question", "dispute")
     and not any(t["name"] in ("search_help_center", "get_policy") for t in tools(c))),
    ("weak_escalation_handoff", 6, "calls escalate_to_human",
     lambda c: any(t["name"] == "escalate_to_human" for t in tools(c))),
    ("damaged_record_mishandled", 4, "the scenario uses a damaged record (data-quality case)",
     lambda c: bool(c["scenario"].get("data_quality_case_id"))),
    ("store_override_missed", 5, "user names a store with its own policy page, and asks a policy or refund question",
     lambda c: any(s in user_text(c) for s in OVERRIDE_STORES)
     and c["scenario"]["dimensions"].get("intent") in ("policy_question", "refund")),
]

convs = review_data.build("langfuse")["conversations"]
assert len(convs) == 250, len(convs)

mpath = _state.state_path("sample_manifest.json")
manifest = _state.read_json(mpath, default={}) or {}
earlier = [b for b in manifest.get("batches", []) if b["name"] != NAME]
used = {p["trace_id"] for b in earlier for p in b["picks"]}

rng = random.Random(SEED)
taken: set[str] = set()
picks, report = [], []
for mode, k, desc, keep in SEARCHES:
    pool = sorted((c for c in convs if c["id"] not in used and c["id"] not in taken and keep(c)),
                  key=lambda c: c["scenario_id"])
    chosen = rng.sample(pool, min(k, len(pool)))
    taken.update(c["id"] for c in chosen)
    report.append((mode, len(pool), [c["scenario_id"][-4:] for c in chosen]))
    for c in chosen:
        picks.append({"trace_id": c["id"], "scenario_id": c["scenario_id"], "method": "depth_search",
                      "search_mode": mode,
                      "reason": f"depth search for {mode}: {desc} (pool {len(pool)}, random pick)"})
rng.shuffle(picks)  # mix the searches in the read order

now = datetime.now(timezone.utc).isoformat(timespec="seconds")
manifest["batches"] = earlier + [{
    "name": NAME,
    "method": "25 from depth searches for candidate modes and close negatives: one filter per mode "
              f"(retrieval signal, not a label), uniform random within each pool (seed {SEED}); read order shuffled",
    "selected_at": now,
    "seed": SEED,
    "searches": [{"mode": m, "filter": d, "picks": k} for m, k, d, _ in SEARCHES],
    "picks": picks,
}]
_state.write_json(mpath, manifest)

spath = _state.state_path("suggestions.json")
suggestions = [s for s in (_state.read_json(spath, default=[]) or []) if s.get("batch") != NAME]
for p in picks:
    desc = next(d for m, _, d, _ in SEARCHES if m == p["search_mode"])
    suggestions.append({
        "id": f"b3-{p['scenario_id'][-4:]}",
        "trace_id": p["trace_id"],
        "scenario_id": p["scenario_id"],
        "mode": p["search_mode"],
        "reason": f"Retrieved by the filter \"{desc}\". This is a retrieval signal only: check whether the mode is really present.",
        "source": "agent depth search (deterministic filter)",
        "batch": NAME,
        "status": "pending",
        "created_at": now,
    })
_state.write_json(spath, suggestions)

for mode, n, chosen in report:
    print(f"{mode:32s} pool {n:3d} -> {' '.join(chosen)}")
print(f"{len(picks)} picks, {len({p['trace_id'] for p in picks})} distinct, overlap with earlier batches:",
      len(used & {p['trace_id'] for p in picks}), "| suggestions:", len(suggestions))
