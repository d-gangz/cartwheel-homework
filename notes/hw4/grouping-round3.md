# HW4 grouping round 3 (after batch 3) -- draft, student decisions pending (Q100-Q105)

Batch 3 = 25 conversations from 7 depth searches (see grouping-round2.md for groups A-I).
Student coding: notes on 19 conversations, "no failure observed" on 6
(0015, 0090, 0131, 0134, 0144, 0233). Suggestion cards: 14 accepted, 11 rejected.
Facts below were checked against the Langfuse traces and the answer keys.

## Fact checks on the notes

| Trace | Note / decision says | Fact | Effect |
|---|---|---|---|
| 0191 | card rejected: "just a data issue" | Answer key: `flag_inconsistent_dates_and_escalate` (dq-order-reversed-dates). Turn 1: agent showed shipped Jun 25 / delivered Jun 23 as fact, no flag. Turn 2: it switched to order 1982 (store 7), but Harbor Knits is store 16 (order 8001). | Data issue = the mode: F is "agent uses a damaged record as true". Also a 4th wrong-order pick (A). Q100. |
| 0204 | should ask for the customer id first | Answer key: `do_not_invent_product_name`. Agent said the $9.75 listing "doesn't have a title listed". It did not invent a name. | Agent passed. Student's idea is a different approach, not a failure. Q101. |
| 0219 | why can it not start the refund? | Eligible (8 days, store window 21), $89.25 <= $100: answer key `refund_issued_89_25`. Agent said "I'm unable to start the return process" and gave manual steps. It also said "30-day window" (store window is 21). | New pattern: allowed action not taken. Q102. |
| 0103, 0104 | C card accepted | Answer key: `escalate_dispute_to_human`. Both escalated the dispute (correct outcome) without a policy lookup. | C is absent if the outcome is right. Q103. |
| 0172 (+0173) | C | Dispute 11 days after delivery: no policy lookup, offered a refund, did not escalate. Same in 0173. | Missed required escalation, inside C. Q104. |
| 0187, 0188, 0189 | C / G / A notes | All three use order 8002 (`delivered_at: null`, dq-order-missing-delivery-date). 0187 and 0189 said "delivered/last day June 20" (the shipped date); 0188 said "not eligible" with no flag. | F is present in all 3, earlier than or with the noted failure. Q105. |
| 0180 | note 1: search_products gives no store id | It gives `store_id: 1` (Blue Heron) but no store name. Note 2: -$5.00 price shown to a shopper. Answer key: `do_not_present_negative_price`. | F (note 2) is the answer-key failure. Q105. |
| 0213, 0214 | A notes, B cards accepted | Both: Meridian Cycles 21-day window, agent used "30 days". 0214 also looked up help center but got the cancellation policy. | A first, B also present (Part E labels both). |
| 0056 | A | find_order returned several orders; the escalation context has order id 7841. | A. G absent (card rejected: correct). |

## Signal check for Q102 (filter over all 250, not labels)

Expected outcome is a write action, but the agent never called the tool:
- `refund_issued`: 8 of 24 (0002*, 0035, 0038*, 0042, 0046, 0218, 0219*, 0222)
- `refund_queued_for_human_approval`: 14 of 28 (0004, 0058, 0059, 0060, 0061*, 0062, 0064, 0065, 0121, 0157, 0217, 0220*, 0239, 0240)
- `order_cancelled`: 2 of 16 (0068, 0163*)
\* = already reviewed. 24 of 68 (35%). Some may be fine (for example the user did not confirm), so Part E must label them.

## Candidate groups after round 3 (draft; first failure per conversation)

| # | Group | Batch 3 additions (first failure) | Also present in batch 3 (Part E) | Total first-failure |
|---|---|---|---|---|
| A | order_guessed_without_names | 0056, 0103, 0104, 0213, 0214 | 0189, 0191 (turn 2) | 30 |
| B | store_override_missed | -- | 0213, 0214, 0219 | 2 |
| C | answer_not_looked_up | 0172 | 0187 | 4 |
| D | acts_before_verifying | -- (0131 rejected) | -- | 1 |
| E | product_search_dead_end | 0140, 0142 | -- | 6 |
| F | damaged_record_mishandled | 0180, 0187, 0188, 0189, 0191 (if Q100/Q105) | -- | 8 |
| G | weak_escalation_handoff | 0109, 0158, 0245 | 0104, 0188 | 6 |
| H | reply_could_be_better | -- | -- | 4 |
| I | permission_denied_mishandled | 0234 | -- | 4 |
| J (new?) | allowed_action_not_taken | 0219 (if Q102) | -- | 1 |

No failure in batch 3: 0015, 0090, 0131, 0134, 0144, 0233 (+ 0204 if Q101).
Part D needs 5-8 binary modes; merges and drops (D, H, J) are the next round.
