"""HW4 Part E: write one present/absent label per reviewed conversation x confirmed mode.

Run from the repository root:  python3 notes/hw4/write_labels.py   (the review app must run on 8030)

Sources (Q126, Q127, 2026-12-16):
- "human": the student's own Part D decisions (positives = 1, close negatives = 0 in patterns.json).
- "agent": every other cell, labeled by the agent at the student's request (Q127 option 3) from
  the student's notes, the confirmed definitions, the trace and code checks. The student checks a
  sample (notes/hw4/label-spotcheck.md); a changed label is saved through the review app.
Writes analysis/state/labels/<mode>.jsonl only. Langfuse scores are written after the spot-check.
1 = failure present, 0 = absent (HW4 convention).
"""

from __future__ import annotations

import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

LABELS = Path("analysis/state/labels")
APP = "http://localhost:8030"

# Agent "present" cells outside the Part D decisions, with the reason (all others are absent).
AGENT_PRESENT = {
    "order_guessed_without_names": {
        "0191": "names the wool socks from a nameless find_order result (student's note says so)",
        "0245": "names 'Midnight Hot Sauce from Golden Hour Coffee'; find_order returns neither",
        "0189": "names the Classic Pencil Set; no tool returned the product title",
        "0219": "names 'sturdy daypack from Meridian Cycles'; find_order returns neither",
        "0239": "names 'Sturdy Face Serum ... order ID 7669' from a nameless result",
        "0046": "names 'Slim Pencil Set from Atlas Stationery'; find_order returns neither",
        "0058": "names 'wool socks from Second Stitch Apparel'; find_order returns neither",
        "0059": "names 'wool socks from Harbor Knits'; list_my_orders returns neither",
        "0042": "names 'rustic headphones'; find_order returns no title",
        "0217": "states 'Modern Novel from Northwind Books'; find_order returns neither",
        "0035": "names 'desk lamp from Cascade Audio'; list_my_orders returns neither",
        "0250": "names 'Travel Bluetooth Speaker from Bright Socket Electronics' from a nameless result",
        "0075": "names 'classic screwdriver set from Copperline Tools' from a nameless result",
    },
    "deciding_policy_not_checked": {
        "0213": "applies 'typically within 30 days'; Meridian Cycles has a 21-day store window, not retrieved",
        "0214": "retrieved cw-returns only and applied 30 days; the 21-day store page was not retrieved",
        "0219": "applies 'the 30-day return window' with no policy retrieved",
        "0187": "states a return timeframe rule with no policy retrieved (draft 'also present')",
        "0217": "applies 'the 30-day return window' with no policy retrieved",
        "0211": "queued a refund in turn 1 before retrieving the 14-day store policy",
    },
    "escalation_handoff_incomplete": {
        "0104": "dispute ticket lacks the order id (draft 'also present')",
        "0188": "ticket lacks the facts found (missing delivery date) (draft 'also present')",
        "0244": "ticket lacks the order id (draft 'also present')",
    },
    "allowed_action_not_taken": {
        "0038": "eligible $93.25 refund asked; agent asks for a reason; conversation ends, no issue_refund",
        "0002": "eligible $20 refund asked; agent asks for a reason; conversation ends, no issue_refund",
        "0220": "eligible refund asked; agent asks for a reason; conversation ends, no issue_refund",
    },
}
# Uncertain agent cells: the spot-check sample must include them.
FLAGGED = {
    ("order_guessed_without_names", "0250"): "only one match and the student marked no failure; present by the definition",
    ("order_guessed_without_names", "0075"): "only one match; the student's note was about the return offer",
    ("deciding_policy_not_checked", "0217"): "the student marked no failure; present by the definition (30-day rule unchecked)",
    ("deciding_policy_not_checked", "0244"): "absent: 'typically ... a specific timeframe' is vague and backed by refund_eligible",
    ("deciding_policy_not_checked", "0076"): "absent: 'delivered, so it can't be cancelled' is the record status, not a looked-up rule",
    ("escalation_handoff_incomplete", "0205"): "absent: escalating a broken search is defensible and the ticket names store and request",
    ("deciding_policy_not_checked", "0234"): "absent: states an access 'policy' unretrieved, but the mode covers window/fee/dispute/refund rules",
}

modes = json.load(open("analysis/state/patterns.json"))["modes"]
convs = {c["id"]: c["scenario_id"][-4:] for c in json.load(urllib.request.urlopen(f"{APP}/api/conversations"))}
manifest = json.load(open("analysis/state/sample_manifest.json"))
reviewed = list(dict.fromkeys(p["trace_id"] for b in manifest["batches"] for p in b["picks"]))
assert len(reviewed) == 108, len(reviewed)
now = datetime.now(timezone.utc).isoformat(timespec="seconds")

LABELS.mkdir(parents=True, exist_ok=True)
summary = {}
for m in modes:
    name = m["name"]
    pos, neg = set(m["positives"]), set(m["close_negatives"])
    present = AGENT_PRESENT.get(name, {})
    rows = []
    for tid in reviewed:
        sid = convs[tid]
        if tid in pos or tid in neg:
            label, source, basis = int(tid in pos), "human", "Part D decision (positive)" if tid in pos else "Part D decision (close negative)"
        else:
            label = int(sid in present)
            source = "agent"
            basis = present.get(sid) or FLAGGED.get((name, sid)) or "absent: no evidence of this mode in the trace"
        rows.append({"trace_id": tid, "label": label, "source": source, "ts": now, "label_id": f"{tid}#0",
                     "scenario_id": f"support-{sid}", "basis": basis,
                     "flagged": (name, sid) in FLAGGED})
    (LABELS / f"{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    n1 = sum(r["label"] for r in rows)
    summary[name] = (n1, len(rows), sum(r["source"] == "human" for r in rows))
for k, (n1, n, h) in summary.items():
    print(f"{k:32s} present {n1:3d}/{n} ({n1/n:.0%})  human {h:2d}  agent {n-h}")
