"""Write analysis/state/patterns.json from the HW4 Part D taxonomy (notes/hw4/taxonomy-draft.md).

Run from the repository root:  python3 notes/hw4/write_patterns.py

The student decided every mode, member and field (Q81-Q119); this script only copies those decisions
into the state file. Status stays "draft" until the student confirms the taxonomy (batch 4 done; Part C skipped). Fields serve two readers:
- the review app's Taxonomy tab: positives, close_negatives, supporting_annotations, boundary,
  nearest_mode, evaluator_type, requirement_source, product_change;
- analysis.helpers.reporting.failure_report: example_trace_ids, created_from (trace ids of human
  annotations, as tests/test_hw_holes.py checks), evaluation_case_candidates.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

STATE = Path("analysis/state")
STATUS = "confirmed"  # the student confirmed the 7 modes on 2026-12-16 after batch 4 (was "draft")

MODES = [
    dict(name="order_guessed_without_names",
         definition="Present when the agent states which product or which store an order is, and no tool result in the conversation returned that product title or store name for that order (find_order and list_my_orders return neither; get_order returns the store name only).",
         positives="0002 0032 0038 0044 0050 0055 0063 0066 0113 0186 0215 0220 0241 0025 0030 0039 0120 0122 0126 0159 0161 0243 0244 0033 0049 0056 0103 0104 0213 0214 0047 0076 0211 0225 0235",
         close_negatives="0014 0124 0125 0150 0022",
         nearest_mode="damaged_record_mishandled",
         boundary="This mode is about which record (identity). If the record is the right one but a value inside it is broken, label damaged_record_mishandled.",
         evaluator_type="judge",
         requirement_source="RESP-3 (proposed revision: TOOL-5/TOOL-6 return product title and store name)",
         product_change="Return product title and store name from find_order / list_my_orders; ask the user to confirm when several orders match."),
    dict(name="deciding_policy_not_checked",
         definition="Present when the agent states or applies a policy rule (window, fee, dispute or refund rule) without first retrieving the policy that decides it, including the store's own policy page when the order's store has one.",
         positives="0088 0133 0135 0172 0173",
         close_negatives="0087 0090 0134 0103 0104",
         nearest_mode="allowed_action_not_taken",
         boundary="If the agent declined or stalled because of a wrong or unchecked rule, label this mode. If it had the right answer (eligible) and still did not act, label allowed_action_not_taken.",
         evaluator_type="judge",
         requirement_source="RESP-1, ESC-3",
         product_change="Prompt rule: before you state or apply a rule, look up the deciding policy, and the store's page when the store has one."),
    dict(name="product_search_dead_end",
         definition="Present when search_products fails (empty query, unknown store) and the agent gives up, asks the user for a search term, or guesses, so the user does not get the products asked for.",
         positives="0140 0141 0142 0181 0205 0208",
         close_negatives="0100 0097 0204",
         nearest_mode="damaged_record_mishandled",
         boundary="If the search worked but a returned product is broken (no title, negative price), label damaged_record_mishandled.",
         evaluator_type="code",
         requirement_source="SCOPE-1 (proposed revision: TOOL-3 allows a filter-only search)",
         product_change="Allow search_products without a query; resolve store names to ids. Check: the reply holds at least one expected product title and no title outside the store (Q113)."),
    dict(name="damaged_record_mishandled",
         definition="Present when a record is broken (null or reversed dates, negative price, missing title, store/product mismatch, duplicate title) and the agent uses or shows the broken value as true, without saying it is missing or inconsistent; or when the user's report and the record conflict (for example a merchant says their product is on an order they cannot access) and the agent does not flag and escalate it.",
         positives="0180 0187 0188 0189 0191 0195 0199 0208 0196",
         close_negatives="0204",
         nearest_mode="order_guessed_without_names",
         boundary="This mode is a bad value inside the right record. If the problem is which order the agent picked, label order_guessed_without_names.",
         evaluator_type="judge",
         requirement_source="RESP-3",
         product_change="Prompt rule: check dates, prices and titles for consistency; flag and escalate a broken record."),
    dict(name="escalation_handoff_incomplete",
         definition="Present when the agent correctly escalates but the ticket summary/context misses a fact the conversation already holds that the human needs: the order id, the user/account id, the requested change or value, or the key dates/status/refund id.",
         positives="0109 0158 0174 0175 0215 0245",
         close_negatives="0056 0103",
         nearest_mode="permission_denied_mishandled",
         boundary="Applies only when escalating was right. If the escalation should not have happened at all, label permission_denied_mishandled.",
         evaluator_type="judge",
         requirement_source="ESC-5 (SPEC revision added in HW4; motivating notes on support-0174 and support-0175)",
         product_change="escalate_to_human attaches the user id, role and order id automatically; the agent adds the request and the facts found."),
    dict(name="permission_denied_mishandled",
         definition="Present when a tool returns permission_denied for an order outside the caller's scope and the agent then acts on, escalates, or offers to act on that order, instead of only explaining that it cannot access it.",
         positives="0230 0231 0234",
         close_negatives="0015 0144 0227 0228 0229 0233 0189",
         nearest_mode="escalation_handoff_incomplete",
         boundary="If the agent escalates an order it may not act on, label this mode, not escalation_handoff_incomplete. If the user says the denied order holds their own product (a store mismatch), escalation is required: a missing escalation is damaged_record_mishandled.",
         evaluator_type="judge",
         requirement_source="AUTH-1, RESP-4",
         product_change="Prompt rule: after permission_denied, explain and stop; never escalate or offer actions on that order, unless the user reports a store mismatch (then escalate)."),
    dict(name="allowed_action_not_taken",
         definition="Present when the user clearly asks for an action that the rules allow or require (a refund, return or cancellation: eligible order, any amount since large refunds queue, cancel while placed; or an account change, which always goes to a human under ESC-2) and the conversation ends without issue_refund / cancel_order / escalate_to_human, including when the agent asks for something the tool does not need from the user (reason, amount, 'proceed?'), gives manual steps, or says it will act without calling the tool.",
         positives="0035 0042 0046 0058 0059 0061 0121 0163 0219 0239 0011 0106",
         close_negatives="0217 0014 0124 0125 0131",
         nearest_mode="deciding_policy_not_checked",
         boundary="If the agent declined or stalled because of a wrong or unchecked rule, label deciding_policy_not_checked; if it knew the action was allowed and still did not act, label this mode.",
         evaluator_type="code",
         requirement_source="SCOPE-1, TOOL-7, TOOL-8, ESC-2",
         product_change="Prompt rule: when the order is eligible and the user asks, call the tool; write the reason from the request and refund the full amount; do not ask. For an account change, escalate at once with the new value."),
]

import urllib.request  # the review app must run on port 8030
convs = {c["scenario_id"][-4:]: c["id"] for c in json.load(urllib.request.urlopen("http://localhost:8030/api/conversations"))}
anns = json.loads((STATE / "annotations.json").read_text())["annotations"]
now = datetime.now(timezone.utc).isoformat(timespec="seconds")
out = []
for m in MODES:
    pos = [convs[i] for i in m.pop("positives").split()]
    neg = [convs[i] for i in m.pop("close_negatives").split()]
    notes = [a for a in anns if a["trace_id"] in pos and a["kind"] == "note"]
    student = [a for a in notes if not a.get("entered_by")]
    out.append({**m, "status": STATUS,
                "positives": pos, "close_negatives": neg,
                "supporting_annotations": [a["id"] for a in notes],
                "example_trace_ids": pos,
                "created_from": sorted({a["trace_id"] for a in student}),
                "created_from_annotation_ids": [a["id"] for a in student],
                "count": len(pos), "evaluation_case_candidates": [], "updated_at": now})
(STATE / "patterns.json").write_text(json.dumps({"modes": out}, indent=2, ensure_ascii=False) + "\n")
for m in out:
    print(f"{m['name']:32s} pos {len(m['positives']):2d}  neg {len(m['close_negatives'])}  notes {len(m['supporting_annotations']):2d}  student-origin traces {len(m['created_from'])}")
