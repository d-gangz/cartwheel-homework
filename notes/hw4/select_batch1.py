"""HW4 batch 1: 15 uniform random + 15 cluster representatives.

Run from the repository root:  uv run python notes/hw4/select_batch1.py

- Pool: the 250 final HW3 conversations (multi-turn merged; id = first turn's
  Langfuse trace id), from traces/support_traces.json (same records as Langfuse).
- Random: 15 conversations, uniform, seed SEED.
- Clusters: k-means (k = 15, k-means++ start, an empty cluster is restarted
  on the farthest point) over 6 standardized features of each conversation:
  user turns, tool calls, distinct tools, help-center/policy search used (0/1),
  total tokens, total latency. These come from the review app's loader. The
  course helper's features are not correct for this data: its "tokens" is the
  word count of the first turn, "turn_count" counts messages incl. thinking,
  "has_retrieval" misses search_help_center, and "distinct_tools" is not
  updated when turns are merged.
  From each cluster, take the member closest to its centroid that is not
  already a random pick.
- No outcome or failure signal is used: selection sees only the features.

Writes analysis/state/sample_manifest.json (adds or replaces the "batch 1" entry).
"""

from __future__ import annotations

import math
import random
from datetime import datetime, timezone

from analysis.helpers import _state
from analysis.review_app.data import build

SEED = 4101
K = 15
NAME = "batch 1"
FEATURES = ("user_turns", "tool_calls", "distinct_tools", "help_or_policy_search", "tokens", "latency_s")


def features(c):
    tools = [i for t in c["turns"] for i in t["items"] if i["kind"] == "tool"]
    names = {i["name"] for i in tools}
    return [len(c["turns"]), len(tools), len(names),
            int(bool(names & {"search_help_center", "get_policy"})), c["tokens"], c["latency_s"]]


def standardize(rows):
    n, d = len(rows), len(rows[0])
    mean = [sum(r[j] for r in rows) / n for j in range(d)]
    sd = [math.sqrt(sum((r[j] - mean[j]) ** 2 for r in rows) / n) or 1.0 for j in range(d)]
    return [[(r[j] - mean[j]) / sd[j] for j in range(d)] for r in rows]


def dist(a, b):
    return sum((x - y) ** 2 for x, y in zip(a, b))


def kmeans(v, k, seed, iters=100):
    rng = random.Random(seed)
    cent = [v[rng.randrange(len(v))]]
    while len(cent) < k:  # k-means++ start
        w = [min(dist(x, c) for c in cent) for x in v]
        cent.append(v[rng.choices(range(len(v)), weights=w)[0]])
    assign = [0] * len(v)
    for _ in range(iters):
        new = [min(range(k), key=lambda c: dist(x, cent[c])) for x in v]
        for c in range(k):
            if c not in new:  # restart an empty cluster on the farthest point
                far = max(range(len(v)), key=lambda i: dist(v[i], cent[new[i]]))
                new[far] = c
        cent = [[sum(v[i][j] for i in range(len(v)) if new[i] == c) / new.count(c) for j in range(len(v[0]))]
                for c in range(k)]
        if new == assign:
            break
        assign = new
    return assign, cent


convs = sorted(build("export")["conversations"], key=lambda c: c["scenario_id"])
assert len(convs) == 250, len(convs)
by_id = {c["id"]: c for c in convs}

rng = random.Random(SEED)
random_ids = [c["id"] for c in rng.sample(convs, K)]
picks = [{"trace_id": i, "reason": "uniform random pick", "method": "random"} for i in random_ids]
taken = set(random_ids)

raw = [features(c) for c in convs]
vectors = standardize(raw)
assign, cent = kmeans(vectors, K, SEED)
clusters = []
for c in range(K):
    members = [i for i, a in enumerate(assign) if a == c]
    mean = {f: round(sum(raw[i][j] for i in members) / len(members), 1) for j, f in enumerate(FEATURES)}
    order = sorted(members, key=lambda i: dist(vectors[i], cent[c]))
    rep = next((i for i in order if convs[i]["id"] not in taken), None)
    clusters.append({"cluster": c, "size": len(members), "mean_features": mean})
    if rep is None:
        raise SystemExit(f"cluster {c} has only random picks; change the seed")
    taken.add(convs[rep]["id"])
    picks.append({"trace_id": convs[rep]["id"], "method": "cluster",
                  "reason": f"cluster {c} representative (size {len(members)}; "
                            + ", ".join(f"{k}={v}" for k, v in mean.items()) + ")"})
for p in picks:
    p["scenario_id"] = by_id[p["trace_id"]]["scenario_id"]

path = _state.state_path("sample_manifest.json")
manifest = _state.read_json(path, default={}) or {}
manifest["source"] = "langfuse"
manifest["pool"] = "250 final HW3 support conversations (HW3 run 2026-12-14), multi-turn merged"
batches = [b for b in manifest.get("batches", []) if b["name"] != NAME]
batches.insert(0, {
    "name": NAME,
    "method": f"15 uniform random + 15 cluster representatives (k-means k={K} on {', '.join(FEATURES)}; seed {SEED})",
    "selected_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    "seed": SEED,
    "clusters": clusters,
    "picks": picks,
})
manifest["batches"] = batches
_state.write_json(path, manifest)

print(f"wrote {path}: {len(picks)} picks, {len({p['trace_id'] for p in picks})} distinct")
for p in picks:
    print(f"{p['method']:7} {p['scenario_id']}  {by_id[p['trace_id']]['role']:8}  {p['reason']}")
