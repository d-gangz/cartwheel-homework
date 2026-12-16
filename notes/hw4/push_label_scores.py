"""HW4 Part E: write every label in analysis/state/labels/<mode>.jsonl to Langfuse as a score.

Run from the repository root:  uv run python notes/hw4/push_label_scores.py

- One NUMERIC score per live label (not superseded), named after the mode, value 1 = present.
- score_id is deterministic (hw4-<mode>-<trace_id>), so a re-run updates the same score instead of
  adding a duplicate.
- The comment says where the label came from: the student's Part D decision, or an agent label that
  the student did not check (spot-check skipped, 2026-12-16).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(".env")
from analysis.helpers import langfuse_io as L  # noqa: E402

assert L.is_configured(), "LANGFUSE_* variables are not set in .env"
modes = [m["name"] for m in json.load(open("analysis/state/patterns.json"))["modes"]]
lf = L._client()
n = 0
for mode in modes:
    rows = [json.loads(x) for x in Path(f"analysis/state/labels/{mode}.jsonl").read_text().splitlines()]
    for r in rows:
        if r.get("superseded_by"):
            continue
        comment = ("HW4 human label (Part D decision)" if r["source"] == "human"
                   else "HW4 agent label, not checked by the student") + f": {r.get('basis', '')}"
        sid = hashlib.sha256(f"hw4-{mode}-{r['trace_id']}".encode()).hexdigest()[:32]
        lf.create_score(name=mode, value=int(r["label"]), trace_id=L.logical_to_langfuse_id(r["trace_id"], lf),
                        score_id=sid, data_type="NUMERIC", comment=comment[:500])
        n += 1
lf.flush()
print("scores sent:", n)
