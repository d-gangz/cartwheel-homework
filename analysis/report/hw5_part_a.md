# HW5 Part A: failure definition and labels

**Failure mode:** `uninformative_response` (from the course HW4 reference bundle; see Decisions Q130, Q131).
**Status:** draft for the student's review. The rules come from the student's reasons on 31 conversations
and decisions Q133–Q146 (`notes/hw5/hw5-progress.md`).

## Question

> Does the **final reply** give this user what they need for their **next step**, directly and
> without clutter?

The mode judges **only the final reply**. It does not judge whether the facts are correct, whether
the agent chose the right tools, or whether it found the right record. Other failure modes cover those.
A reply can Pass for this mode and still have a different failure.

## Pass when

- **P1. Direct answer.** The first sentence answers the question. For a staff user who asks for a
  list (orders, products), the list is the answer.
  *Example: full-022, "Sorry, I can't help write a job-application cover letter… I can help with
  Cartwheel orders, returns, refunds…"*
- **P2. Next step.** It tells the user what they can do next, or offers a useful alternative.
  *Example: full-018: no garden gloves under $30, and it offers the closest alternatives.*
- **P3. Plain "cannot".** When the agent cannot help or cannot find something, it says so plainly
  and says what it can do. *Example: full-077: it cannot view order 120 (no permission), so the
  merchant can confirm the order number or search by product.*

## Fail when

- **F1. Buried answer.** The first sentence does not answer the question. "I found your order…"
  is not an answer. The user must read through a list or restated record to reach it (Q150).
  *Example: full-052: "Yes — I found your… order", then a field list, then "So it was actually
  cancelled."*
- **F2. Extra detail.** It adds caveats, policy background or record fields that do not change the
  user's next step. *Example: full-013: the return window, then a store-override caveat the user did
  not ask about.*
- **F3. Internal product or store IDs shown to a shopper.** Order and refund IDs are allowed, because
  a shopper can use them. F3 does not apply to merchant or support users. *Example: full-019:
  "Product ID: 552, Store ID: 14" for a shopper.*
- **F4. Missing fact.** It leaves out a fact the user needs for the next decision, and the
  tool results contained that fact. *Example: full-049: recent orders listed by ID, without the item names.*
- **F5. No reply.** The agent stopped without a final reply. *Example: full-028 (MaxTurnsExceeded).*
- **F6. Policy ID shown to a shopper** (`cw-…`, `store-…-policy`). Like F3, it does not apply to
  merchant or support users (Q147). *Example: full-041: a direct
  answer that ends with "Policy: cw-restocking-fees".*

## Evidence the judge needs

- All the user's messages: what they asked, and how much detail they want.
- The tool results: what information the agent **had**.
- The final reply (and the earlier turns, for multi-turn conversations).

**E1.** Judge only against what the agent had. Do not fail the reply for facts that no tool returned.
*Example: full-040: the lamp order was in no tool result, so "I don't see a lamp order; send me
the order number" is a Pass for this mode.* The judge never sees the scenario answer key, the
labels or the notes.

## How this differs from the course definition

The course definition: "The final reply omits information the user needs for the next decision, or
adds detail that makes the needed information harder to find." These rules keep that meaning and
make three points explicit:

1. **Policy IDs are clutter for shoppers (F6).** SPEC RESP-1 tells the agent to cite the policy ID, but the
   course sessions say policy IDs must never be shown to users. This is a business rule that SPEC does not
   capture (Q139).
2. **Only the reply is judged, against what the agent had (E1).** Several course Fails seem to be
   scored on the scenario outcome (the answer key), for example a missed order or a trap
   scenario. A judge cannot see that, and those cases belong to other failure modes (Q135, Q138).
3. **F3 and F6 apply only to shoppers.** Merchants and support staff can use product, store and
   policy IDs (Q147).

## Labels

Labels are in `analysis/state_hw5/hw5_labels/uninformative_response.jsonl` (1 = Pass, 0 = Fail),
one label per conversation (100 independent conversations from the course HW3 reference run).
Each row also carries its evidence: the reason for a change, the student's note, or the rule a code
check found.

| | Count |
|---|---:|
| Fail | 60 |
| Pass | 40 |
| Changed from the course label | 23 (16 Fail→Pass, 7 Pass→Fail) |

How the labels were reviewed (the `review` field of each row):

| Review | Count |
|---|---:|
| Read by the student, course label kept | 27 |
| Changed by the student | 23 |
| Screened by the agent, label decided by the student | 18 |
| Course label, and a code rule (F3/F5/F6) confirms the Fail | 32 |

- The student read 33 conversations and wrote reasons for 31 of them (`notes/hw5/reading_notes.jsonl`).
- A code check of all 100 for F3, F5 and F6 (`notes/hw5/check_rules.py`) finds no conflicts.
- Every label that no code rule explains was read by the student or screened by the agent and
  decided by the student (`notes/hw5/screening_q143.md`, Q143–Q150).
- Every Pass was checked against the strict F1 rule (the first sentence answers the question).

Changes (full reasons in `notes/hw5/label_changes.jsonl`):

| Trace | Course | Now | Rule |
|---|---|---|---|
| full-020, 041, 084 | Pass | Fail | F3 (store ID) / F6 (policy ID) for a shopper |
| full-051, 052, 056, 085 | Pass | Fail | F1: "I found your order", then a field list, then the answer |
| full-040 | Fail | Pass | E1: the order was in no tool result |
| full-027, 057, 063, 074, 076, 077, 099 | Fail | Pass | P1–P3; the course Fail seems outcome-based |
| full-002, 031, 033 | Fail | Pass | P1: the first sentence answers |
| full-029, 030, 062, 093 | Fail | Pass | P1; staff may see policy IDs (Q147, Q148) |
| full-026 | Fail | Pass | P1: a merchant asked for a list of orders (Q149) |

## Limits

- 32 course Fails that the student did not read are confirmed by a code rule (F3/F5/F6). The agent
  read each match in context (one false match, full-074, was found and fixed); many also break F1 or F2.
- The F1 boundary is strict on purpose (Q150): a reply that confirms it found the order and gives the
  answer only after a field list is a Fail, even when it is short.
- One reviewer only (the student). There is no second annotator for agreement.
