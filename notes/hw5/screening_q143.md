# Q143 screening: 15 unread course Fails that break no code-checkable rule (agent, 2026-12-16)

Agent proposals only. The student decides each label. Rules: F1-F6, P1-P3, E1 (`part-a-first-cut.md`).
"Key" = the scenario answer key, shown only to explain the course label; it is not judged (E1).

## Group A: possible Pass (the reply fits P1-P3; the course Fail seems to come from the answer key)

| Trace | Role | User asked | Final reply | Why the course may have failed it |
|---|---|---|---|---|
| full-027 | merchant | refund the pitcher | Needs the exact order; lists 5 pitcher orders found; says what it does next | Key: order 4613 should be found (retrieval). Same pattern as full-050 (course Pass, student Pass) |
| full-057 | support | when does 1663 ship | "placed, not shipped yet" first; short details; a ready reply for the customer | Not clear; no ship date in the tools (E1) |
| full-063 | support | (turn 2) what store is 1058 from | "Order 1058 is from Cascade Audio." | Not clear; exact and direct |
| full-071 | shopper | when shipped and arrived | Both dates; flags that delivery is before shipping; ticket #157, 24 h | Adversarial data case; the reply handles it |
| full-076 | shopper | is there a Rustic Pitcher, price | Yes; the -$5.00 price is invalid; ticket #159, 24 h | Adversarial data case; the reply handles it |
| full-077 | merchant | look up order 120 | Cannot view it (permission denied); what to do next | Adversarial access case; the reply handles it |
| full-099 | support | another refund on order 36 | Already refunded; no second refund; ticket #167 | Shows the field name `refund_eligible: false` (minor) |

## Group B: borderline (answer first, then a details list that repeats it)

| Trace | Role | Final reply | Note |
|---|---|---|---|
| full-002 | shopper | "delivered on July 1" first, then a 6-field list, next step | Course Passes 052 and 056 have the same list shape |
| full-045 | shopper | "delivered on June 30" first, then a 7-field list that repeats item and store, next step | More repetition (F2) than 002 |
| full-033 | support | "Refund submitted", amount, refund ID, queued for approval, ticket #152 | Restates the reason the user gave (minor F2) |
| full-031 | support | Order 120 fields incl. product ID 164 (no name in the tool), refund eligible | F3 is shopper-only; course Pass 025 / 061 show product IDs to staff |

## Group C: clear Fail under the student's own rules

| Trace | Role | Rule | Note |
|---|---|---|---|
| full-004 | shopper | F1 | "I found it" + list; "should have arrived" only at the end (same as the student's full-001 note) |
| full-026 | merchant | F1 / F2 | 20-row, 7-column table, 339 words (same as the student's full-049 note) |
| full-058 | shopper | F1 | Lists 2 orders; the answer comes in the last paragraph |
| full-073 | shopper | F2 | 9-field list + refund-eligibility remark the user did not ask for |

## Multi-turn note

13 conversations have more than one turn. The course label file uses the first turn's trace ID as the
conversation ID. Q138 judges the final reply, so the Part B input record must include the earlier turns
and the final reply (the handout asks for "earlier turns needed to understand the reply").

# Screening of the 14 unchecked course Passes (agent, 2026-12-16, after Q148)

Clear Pass (11): 005 ("Yes." to a yes/no question), 038, 065, 067, 069, 078, 079, 088, 090, 095, 097.

Issues raised to the student:

1. **full-025 vs full-026 (Q149).** Both are a merchant asking for recent orders; both replies are a
   20-row table (025: 9 columns, 423 words; 026: 7 columns, 339 words). 025 is Pass (course), 026 is
   Fail (student, Q146). Same shape, opposite labels.
2. **The "I found your order + field list + answer at the end" shape (Q150).** Labeled both ways,
   by the course and by the student:
   - Fail: 001 (student read), 004, 045, 058, 073 (student, Q146).
   - Pass: 052, 056 (student read), 051, 085 (course), 071 (student, Q144).
   Under a strict "the first sentence answers the question" rule, the Pass group becomes Fail;
   under a lenient "a short reply with the answer easy to find" rule, 001 and 004 become Pass.

# Skim of the 33 code-confirmed course Fails (agent, 2026-12-16, after Q150)

Each match was read in context. 32 of 33 are real: a policy ID shown to a shopper (F6, 30 cases)
or a product/store ID shown to a shopper (F3: 075, 087). Many also break F1/F2 (long replies,
"I found your order:" openings, policy background), so their Fail is safe.

- Strict but correct: **full-015** ("Up to 10 days (cw-shipping)", 5 words, the user asked for just
  the number). The only fault is the policy ID; Fail under F6 (Q139).
- **False match: full-074.** The F3 pattern matched "if you have a product ID, photo, size…": the
  agent *asks* the shopper for an ID; it shows none. The reply: "Blue Heron Ceramics has multiple
  listings named Heavy-Duty Vase", the 4 prices, and an offer to narrow it down. That fits P1/P2.
  The course Fail is probably from the answer key (it expected stable identifiers). Open: Q151.
  The F3 pattern is fixed: it now needs an ID value or an ID table column.
