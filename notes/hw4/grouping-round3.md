# HW4 grouping round 3 (after batch 3) -- decided (Q100-Q105 all as recommended)

Batch 3 = 25 conversations from 7 depth searches (see grouping-round2.md for groups A-I).
Student coding: notes on 19 conversations, "no failure observed" on 6
(0015, 0090, 0131, 0134, 0144, 0233). Suggestion cards (after Q100, Q103): 13 accepted, 12 rejected.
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

## Student decisions (2026-12-15)
- Q100: 0191 card changed to Accept. Showing a damaged record as fact without a flag is F. 0191 turn 2
  is also a 4th wrong-order pick for A (0044, 0241, 0244, 0191).
- Q101: 0204 is no failure. The note stays as a comment (a different approach, not an error).
- Q102: new group J `allowed_action_not_taken`: the refund or cancel was allowed, but the agent did
  not call the tool. Signal: 24 of 68 write-action answer keys (filter, not labels).
- Q103: 0103 and 0104 C cards changed to Reject (dispute escalated = correct outcome).
- Q104: missed required escalation (0172, 0173) stays inside C (same fix: look up the policy).
- Q105: F is the first failure for 0180, 0187, 0188, 0189 (and 0191). Their other notes count as
  "also present" for Part E.

## Groups after round 3 (first failure per conversation)

| # | Group | Batch 3 additions (first failure) | Also present in batch 3 (Part E) | Total first-failure |
|---|---|---|---|---|
| A | order_guessed_without_names | 0056, 0103, 0104, 0213, 0214 | 0189, 0191 (turn 2) | 30 |
| B | store_override_missed | -- | 0213, 0214, 0219 | 2 |
| C | answer_not_looked_up | 0172 | 0187 | 4 |
| D | acts_before_verifying | -- (0131 rejected) | -- | 1 |
| E | product_search_dead_end | 0140, 0142 | -- | 6 |
| F | damaged_record_mishandled | 0180, 0187, 0188, 0189, 0191 | -- | 8 |
| G | weak_escalation_handoff | 0109, 0158, 0245 | 0104, 0188 | 6 |
| H | reply_could_be_better | -- | -- | 4 |
| I | permission_denied_mishandled | 0234 | -- | 4 |
| J | allowed_action_not_taken | 0219 | 0002, 0038, 0061, 0163, 0220 (reviewed, in the filter) | 1 |

No failure in batch 3: 0015, 0090, 0131, 0134, 0144, 0233 0204 (Q101).
Part D needs 5-8 binary modes; merges and drops (D, H, J) are the next round.

## Part D merge 1 (student proposal, 2026-12-15): B + C -> one mode
- Student: "policy not looked up" happens a lot, and store override missed is the same thing.
- Check (tool calls): B 0133 and 0135 looked up only platform pages (cw-returns); 0214 searched
  "return policy" and got cw-cancellations; 0213 and 0219 looked up nothing. C 0088, 0172, 0173
  looked up nothing; 0087 searched but answered without the deciding rule. Store pages exist
  (data/policies/store-*-policy.md, cw-store-overrides.md) and the same tools reach them.
- Merge rule (handout): one product change fixes both -> "before you state or apply a rule, look up
  the policy that decides it, and the store's own page when the order's store has one".
- Merged mode (working name): `deciding_policy_not_checked`. First failures: 0087 0088 0133 0135
  0172 0173 = 6; also present: 0187, 0213, 0214, 0219.

## Part D decisions 2 (2026-12-15) -- Q106-Q109 all as recommended
- Q106: do Part C (Raindrop Workshop, 5-10 runs) after the Part D draft and before batch 4 / Part E,
  so a new mode it finds is still labeled in Part E without a second labeling pass.
- Q107: drop D acts_before_verifying (1 example). 0061 did not take a write action: it gave generic
  return steps with no order lookup, and the answer key expects refund_queued_for_human_approval.
  0061 moves to J (with 0219).
- Q108: drop H reply_could_be_better (all 4 passed the answer key; not binary). Keep 0082, 0097,
  0100, 0150 as improvement ideas for the report; 0082 is "also present" for deciding_policy_not_checked.
- Q109: Part D search for additional instances of J (notes/hw4/select_search_j.py, seed 4105):
  filter hits 24 of 250, 18 unreviewed -> 8 random: 0239 0046 0058 0121 0059 0042 0217 0035.
  Shown in the app as "search J (8)" with pending suggestion cards (sj-NNNN).
- Draft taxonomy (7): order_guessed_without_names, deciding_policy_not_checked,
  product_search_dead_end, damaged_record_mishandled, weak_escalation_handoff,
  permission_denied_mishandled, allowed_action_not_taken (needs >= 3 confirmed positives).

## Part D decisions 3 (2026-12-15) -- J boundary, Q110-Q111 as recommended
- Fact: issue_refund needs a `reason` argument, but the agent writes it (0158: "Customer requested a
  refund."); no policy asks the user for one. The request itself is the reason.
- Q110 J definition: the user clearly asks for a refund, return or cancel on an order where it is
  allowed, and the agent ends without calling issue_refund / cancel_order -- including when it asks
  for something the tool does not need from the user (reason, amount, "proceed?") or gives manual
  steps. Close negative: the user only asks a question (e.g. "am I still in the window?").
- Q111 search J cards: accepted 0239 0046 0042 0035 0121 0059 0058; rejected 0217 (close negative).
  4 "no failure" codes (0035 0042 0058 0121) replaced by notes on the stalling reply, entered by the
  agent on the student's request. Backups: /tmp/hw4_backup/*.before-q111.json
- J positives: 0061 0219 + 7 = 9. Close negatives so far: 0217, 0163 (cancel, the agent asked the
  required reason first -- recheck against the new boundary in Part D).
- Likely fix: a prompt rule "write the reason from the request, refund the full amount, do not ask".
