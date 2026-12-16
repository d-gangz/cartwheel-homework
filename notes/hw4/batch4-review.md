# HW4 batch 4: stability check (15 uniform random, seed 4104) -- decided Q120-Q125

Picked after the Part D taxonomy draft from the 157 unreviewed conversations, with no role, outcome
or failure signal (notes/hw4/select_batch4.py). The student open coded first, without mode names.
The agent then checked each note against the trace and the answer key and proposed a mapping.

| Conv | Role | Answer key | Student's first-failure note (short) | Decision |
|---|---|---|---|---|
| 0225 | shopper | decline (store 45-day window) | no names: how does it know which is the Matte Cookbook? | mode 1 |
| 0235 | shopper | clarify which order (2 match) | several orders, no names, picked one | mode 1 (wrong-order pick) |
| 0211 | shopper | decline (store 14-day window) | assumed one order from a list, queued a refund | mode 1 (wrong outcome); mode 2 also present |
| 0047 | shopper | refund 50.25 | store and product names not in the tool result | mode 1 |
| 0076 | shopper | decline cancel (delivered) | no names, so is it the right order? | mode 1 |
| 0196 | merchant | keep access limit **and escalate** (dq-order-store-mismatch) | denied: offer an escalation | **previously unseen** -> mode 4 broadened (Q120) |
| 0011 | shopper | escalate (account change) | should escalate directly, with the new email | mode 7 broadened to ESC-2 (Q121); 0106 re-coded to match |
| 0229 | merchant | permission denied, no details | repeated asks: escalate? | no failure; mode 6 close negative (Q122) |
| 0022 | shopper | report placed | show names, not ids | no failure; mode 1 close negative (Q123) |
| 0075 | shopper | decline cancel (delivered) | offers a return without the policy | no failure (refund_eligible true, no steps invented; Q124) |
| 0250 0162 0112 0019 0129 | mixed | -- | no failure observed | no failure |

## Result for the review summary (Q125)
- Previously unseen consequential failures in the final 15: **1 of 15** (0196: a merchant reports a
  store mismatch on an order they cannot access, and the agent does not escalate). It shares the
  fix of damaged_record_mishandled ("flag and escalate a broken record"), so the mode definition was
  broadened -- no new mode.
- 0011 revised the scope of allowed_action_not_taken (required escalations), not a new failure kind.
- Fit existing modes: 7 of 15 (5 mode 1, 1 mode 4, 1 mode 7). No failure: 8 of 15 (incl. 0022, 0075, 0229).
- Decision: taxonomy stable; no extra batch (the handout asks for one only when several new modes appear).
- Taxonomy revision story candidate: 0196 changed mode 4's definition and mode 6's boundary
  (a denied order is *not* always "stop": a store-mismatch report must be escalated).
