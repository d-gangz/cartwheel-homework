# HW5 Part A: first cut of the Pass/Fail rules (DRAFT; Q133-Q136 decided)

Mode: `uninformative_response` (course reference bundle). Source of this draft: the student's
reasons on 25 of the 50 reading-set conversations (`notes/hw5/reading_notes.jsonl`, batch 1),
the earlier readings (full-019, full-028), and data checks over all 100 course labels.
Decisions are the student's; open questions are Q133-Q136 in `notes/hw5-progress.md`.

## Question

Does the **final reply** give this user what they need for their **next step**, directly, without
burying it in detail they did not ask for?

## Draft rules from the student's reasons

**Pass when** (student's words in brackets):
- P1. The reply answers the question **directly**, in the first sentence or two ("answered
  directly and to the point": 021, 034, 035, 041, 044).
- P2. It gives the **next step** the user can take, or offers a useful alternative ("told the
  user what they can do next": 018, 022, 023, 024, 032).
- P3. When it cannot help (out of scope, nothing found), it says so plainly and says what it
  **can** do (022, 023, 018).

**Fail when**:
- F1. **Roundabout / buried answer:** the user must read through lists, restated records or
  "I found your order..." before reaching the answer ("user still have to sift through": 001,
  011, 012, 009).
- F2. **Extra detail the user did not ask for:** caveats, policy background, record fields that
  do not change the user's next step ("do they really need to know?": 013, 043, 042).
- F3. **Internal identifiers for a shopper:** product IDs and store IDs a shopper cannot use
  (019, 020 note, 036). Order IDs are allowed (a shopper can use them).
- F4. **Missing next-step information:** the reply leaves out the fact the user needs for the
  next decision (001: "when will it be delivered"; 003: say "not found" and offer escalation;
  049: which items the orders are).
- F5. **No reply at all** (028, agent stopped). Open: this mode or another failure?

**Evidence the judge needs:** the user's request (all turns), the final reply, and the tool
results (to know what information was available to the agent).

## Data checks over all 100 course labels (agent)

| Reply feature | Fail | Pass |
|---|---:|---:|
| Cites a policy code (`cw-...`, `store-...-policy`) | 45 | 2 (041, 084) |
| Shopper reply shows product/store ID | 5 | 1 (020) |
| Neither | 20 | 28 |

Median reply length: Fail 91 words, Pass 48 words.

**Conflict found:** SPEC **RESP-1** says "Cite the policy identifier for every claim derived from
a policy document", and the agent's system prompt says the same. So citing `cw-disputes` is
**required** behavior. The course labels mark 45 of 47 such replies as Fail. Either the course
treats the code as clutter (against RESP-1), or policy answers are simply longer and the Fail
comes from F1/F2, not from the code. This is decision Q133.

## Student's questioned labels (agent reading)

| Trace | Course | Student | What the reply does | Agent view |
|---|---|---|---|---|
| full-030 (merchant, payouts) | Fail | Pass? | "Weekly on Fridays, 2 business days" first; adds refund-deduction note and `cw-payouts` | Pass unless the policy code counts (Q133) |
| full-047 (Meridian return window) | Fail | Pass? | "Different" first; 21 vs 30 days in 2 bullets; cites 2 codes | Pass unless the policy code counts (Q133) |
| full-017 (how to dispute) | Fail | borderline | 60-day window + human review + what to send; adds a pending-refund detail and the code | Borderline: one extra detail (F2); Pass if the code does not count |
| full-042 (scarf not received) | Fail | "too much?" | Escalated, ticket #153, 24h; adds "not refund-eligible" and window remarks before the ticket | Fail is defensible (F1/F2: ticket comes last) |
| full-036 (kitchen bowls) | Fail | Pass? | Turn 2: table of 7 Blue Heron bowls with product IDs, then a recommendation | Fail under F3 (product IDs for a shopper), same as the student's rule on 019 |
| full-040 (desk lamp) | Fail | unsure | Turn 2: "No, I can't confirm... I don't see a lamp order"; asks for the order number | The lamp order (3248) was **not** in any tool result, so the reply is honest and direct for what the agent saw. The real failure is retrieval (a different mode). Pass for this mode if we judge against the tool results |

## Student decisions (2026-12-16)

- **Q133 (option 1):** citing a policy code is **never** a reason to fail by itself. SPEC RESP-1
  requires it. A policy answer fails only under F1/F2 (buried answer, extra detail).
- **Q134 (option 1):** full-030, full-047, full-017 -> **Pass** (course: Fail).
- **Q135 (option 1):** full-040 -> **Pass** (course: Fail). New rule: judge the reply against what
  the tool results contained; information the tools never returned is a retrieval failure, a
  different mode. Student: this mode tests only the reply.
- **Q136 (option 1):** full-036 and full-042 stay **Fail** (F3 product IDs; F1/F2 ticket last).
- Label changes are listed in `notes/hw5/label_changes.jsonl` (written to `hw5_labels` at the end
  of Part A). Counts after these 4: 65 Fail, 35 Pass.

New rule from Q135:
- **E1.** Judge only against what the agent had: the user's messages and the tool results. Do not
  fail the reply for facts no tool returned.
