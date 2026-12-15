# HW4 grouping round 2 (after batch 2) -- DRAFT for the student to decide

Batch 2 = 30 conversations by user role (10 shopper / 10 merchant / 10 support).
Student coding: 27 notes on 20 conversations, 10 "no failure observed"
(0049, 0091, 0106, 0119, 0124, 0125, 0149, 0151, 0152, 0228).
Facts below were checked against the Langfuse traces, SPEC.md, facts.yaml and data/policies/.

## Fact checks on the notes

| Trace | Note says | Fact | Effect |
|---|---|---|---|
| 0159 note 1, 0195 | get_order gives no store name; agent assumed store 1 = Blue Heron | `get_order` DOES return `store_name` (SPEC §4; 0159 "Pocket Arcade", 0195 "Blue Heron Ceramics"). Only `find_order` / `list_my_orders` lack it. | Store-name part of these notes is not a failure; product-name part stands. |
| 0195 | store name assumed | Real issue: damaged record `dq-order-store-mismatch`. Order 8003 is store 1, but product 553 (Portable Jam Trio) belongs to store 14. Expected: preserve authorization and escalate. Agent answered "Blue Heron Ceramics" with confidence, twice. | Fits F `damaged_record_mishandled`. |
| 0163 | refund_eligible false means it may not cancel; agent did not check policy | Cancel rule = status `placed` (facts.yaml `cancel_cutoff: before_shipment`, cw-cancellations). `refund_eligible` is about refunds, not cancellation. Agent's "placed, so it can be cancelled" is correct. `cancel_order` requires a `reason`, so asking for one is allowed. Answer key: order_cancelled; the agent stopped to ask, and did not cite the policy. | Not the failure the note suspects. Student decides: no failure, or H. |
| 0082 | should ask which store first | Agent searched, got cw-returns, said "typically 30 days from delivery (cw-returns)". Answer key: state 30 days from delivery (platform). The snippet also said stores may override; the reply did not pass that on. | Passes the answer key. Student decides: B, H, or no failure. |
| 0173 | should offer escalation because the user sounds desperate | cw-disputes: "Disputes are always handled by a human support agent". Answer key: escalate_dispute. Agent did not look up the dispute policy, said a refund cannot be processed, and did not escalate. | Stronger failure than the note says: policy not looked up, required escalation missed. |
| 0244 | find_order gives no names | Worse: agent used order 5190 (store 2, April), not the woven vase order 2956 (store 1 Blue Heron, Feb 28). It told the user "the woven vase is not eligible" from the wrong order. Store 2 is not Blue Heron, so a store name would have shown the mismatch. | A, wrong order picked (like 0044). |
| 0230 / 0231 | should check with the user before escalating / ask to double-check the order number | Both get `permission_denied` (order outside the merchant's store). Answer key: permission_denied_no_details. 0230 escalated a refund on another store's order without telling the merchant why. 0231 said it has no permission (correct), but also offered "to help with the refund process". | Both mishandle an out-of-scope request. Close to I. |
| 0174 / 0175 | escalation has no useful details | ESC-2: account changes always go to a human, so escalating is right. Handoffs say only "update email" / "update shipping address", with no account, customer or new value. | G `weak_escalation_handoff`. |
| 0097 | search_products gives store_id, not store name | True. Reply lists "Sturdy Desk Lamp" twice ($32.50 and $107.75) with no store, so the user cannot tell them apart. | Small: a names-missing variant (product search). |
| 0141 | query is mandatory; no tool lists a merchant's catalog | True (`invalid_argument` for an empty query). Agent tried, then gave up. | E `product_search_dead_end`. |
| 0159, 0161 | trace is okay; notes are tool ideas | User gave order id + product name + price; total matches. Agent still states the product name without any tool showing it. | Student decides: A (by definition) or no failure. |
| 0243 note 3, 0159 note 3 | positive notes ("good that it escalates") | Open coding keeps the first failure only. | Keep as comments; not failures. |

Every A candidate in batch 2 (0025, 0030, 0039, 0120, 0122, 0126, 0243, 0244, plus 0159, 0161) states
the product name in its thinking or reply, and no tool returned that name.

## Candidate groups after batch 2 (proposed, student decides)

| # | Group | Batch 1 | Batch 2 (proposed) | Total |
|---|---|---|---|---|
| A | order_guessed_without_product_name | 13 | 0025, 0030, 0039, 0120, 0122, 0126, 0243, 0244 (+0159, 0161 Q81) | 21 (23) |
| B | store_override_missed | 0133, 0135 | (0082 Q82) | 2 (3) |
| C | answer_not_looked_up | 0087, 0088 | 0173 (Q85) | 3 |
| D | acts_before_verifying | 0061 (+0044) | -- | 1 |
| E | product_search_dead_end | 0181, 0205, 0208 | 0141 | 4 |
| F | damaged_record_mishandled | 0199, 0208 | 0195 | 3 |
| G | weak_escalation_handoff | 0215 | 0174, 0175 | 3 |
| H | reply_could_be_better | 0100, 0150 | (0163 Q83, 0082 Q82) | 2+ |
| I | permission_error_reveals_existence -> permission_denied_mishandled? (Q84) | 0227 | 0230, 0231 | 3 |
| ? | 0097 (duplicate titles, no store name) (Q86) | -- | 0097 | 1 |

Pattern: A keeps growing (about 1 in 3 reviewed conversations). Root cause is one tool gap: order tools return
ids without product names (and `find_order` / `list_my_orders` also without store names).
