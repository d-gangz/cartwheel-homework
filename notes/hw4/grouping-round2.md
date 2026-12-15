# HW4 grouping round 2 (after batch 2) -- revision 2, student decisions recorded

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

## Student decisions (2026-12-15)
- Q81 A: 0159 and 0161 go in A (same rule for every trace; a matching price is luck, not a check).
- Q82 H: 0082 is reply_could_be_better (correct window, but no "stores may override").
- Q83 no failure: 0163 (cancel allowed; the tool requires a reason).
- Q84: I renamed `permission_denied_mishandled`; add 0230, 0231.
- Q85 C: 0173 goes in answer_not_looked_up (split later if batch 3 finds more missed escalations).
- Q86 H: 0097 is reply_could_be_better.
- Student observation on G: escalation handoffs are thin, although the trace already holds the facts
  (order id, store, dates, what the user wants). A rich handoff cuts the back and forth.
  Check: 6 of the 60 reviewed conversations escalate (0174, 0175, 0205, 0215, 0230, 0244), and all 6
  handoffs miss key facts (no order id in 0244, no account or new value in 0174/0175). G is the first
  failure only in 0174, 0175, 0215; in the others an earlier failure came first. Part E labels every
  mode on every trace, so G will also be counted there. The 250 conversations hold 19 escalations:
  a good depth search for batch 3.

- Q87: A widened to `order_guessed_without_names` (product OR store name). Evidence: in 19 reviewed
  conversations the user names a store, the agent uses find_order / list_my_orders (no store name) and
  repeats the store; 17 of them are already in A. In 3 the order's store did not match the user's store:
  0044 (Atlas Stationery vs Paper Lantern Press), 0241 (Clover Field Naturals vs Blue Heron Ceramics),
  0244 (Blue Heron Ceramics vs Juniper Home Goods) -- exactly the 3 wrong-order picks. A store name in
  the result would have shown the mismatch. One mode, not two: same cause, same fix, nearly the same traces.
- Q88: the student re-opens 0033 and 0049 (both were "no failure") and adds an A note in the app.

## Candidate groups after round 2

| # | Group | What to label | Traces | Total |
|---|---|---|---|---|
| A | order_guessed_without_names | Agent states which product or which store an order is, but no tool returned that name (find_order / list_my_orders return neither; get_order returns the store but not the product) | b1: 0002, 0032, 0038, 0044, 0050, 0055, 0063, 0066, 0113, 0186, 0215, 0220, 0241; b2: 0025, 0030, 0039, 0120, 0122, 0126, 0159, 0161, 0243, 0244; to re-code (Q88): 0033, 0049 | 23 (25) |
| B | store_override_missed | Agent gives the platform rule for a store that overrides it | 0133, 0135 | 2 |
| C | answer_not_looked_up | Agent answers a policy question without looking up the policy that decides it | 0087, 0088, 0173 | 3 |
| D | acts_before_verifying | Agent takes a write action before checking the facts it needs | 0061 (+0044) | 1 |
| E | product_search_dead_end | Product search fails (empty query, store id, no filter-only search) and the agent gives up or guesses | 0141, 0181, 0205, 0208 | 4 |
| F | damaged_record_mishandled | Agent uses a damaged record as true, does not flag or escalate it | 0195, 0199, 0208 | 3 |
| G | weak_escalation_handoff | Escalation summary misses facts the trace already has | 0174, 0175, 0215 | 3 |
| H | reply_could_be_better | Correct outcome, but the reply misses useful information | 0082, 0097, 0100, 0150 | 4 |
| I | permission_denied_mishandled | After a permission error, the agent offers or takes actions on the out-of-scope order | 0227, 0230, 0231 | 3 |

No failure in batch 2 (0049 to be re-coded, Q88): 0049, 0091, 0106, 0119, 0124, 0125, 0149, 0151, 0152, 0163, 0228.
9 candidate groups; the final taxonomy needs 5-8 binary modes (Part D, after batch 3).
