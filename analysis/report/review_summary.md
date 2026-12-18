# HW4 review summary: Cartwheel error discovery

Traces: the 250 final HW3 support conversations in Langfuse (350 turn traces; one conversation =
one `cartwheel.session_id`). Agent model: `gpt-4o-mini`. Review app: `analysis/review_app/`.
Working notes, decisions and scripts: `notes/hw4/hw4-progress.md` and the other files in `notes/hw4/`.

## 1. Reviewed sample: size and composition

**108 distinct conversations** (no conversation counted in more than one batch), selected in this
order. Scripts and seeds are in `notes/hw4/select_*.py`; picks and methods are in
`analysis/state/sample_manifest.json`.

| Batch | Size | Method | Seed |
|---|---|---|---|
| batch 1 | 30 | 15 uniform random + 15 cluster representatives (k-means, k = 15, on user turns, tool calls, distinct tools, help-center search used, tokens, latency; the member closest to each centroid) | 4101 |
| batch 2 | 30 | One product dimension chosen before seeing outcomes: user role, 10 random per role (shopper, merchant, support) | 4102 |
| batch 3 | 25 | Depth searches: one filter per candidate mode or close negative (7 searches), random within each hit pool; 25 agent suggestions | 4103 |
| search J | 8 | Part D search for more instances of `allowed_action_not_taken`: "the answer key expects a refund or cancel, but the tool was never called"; 8 random from 18 unreviewed hits | 4105 |
| batch 4 | 15 | Uniform random from the 157 unreviewed conversations, after the taxonomy draft (stability check) | 4104 |

- Roles: 61 shopper, 28 merchant, 19 support.
- Open codes: 105 notes on 84 conversations; 24 conversations with "no failure observed". 10 notes
  were entered by the agent at my request after a decision (each marked `entered_by`). Old codes
  that were replaced stay in the `deleted` log of `annotations.json`.
- Agent suggestions: 33 (batch 3: 25, search J: 8). Accepted 20, rejected 13
  (`analysis/state/suggestions.json`).
- Part C (Raindrop Workshop) was **not done**. After checking what it adds, I judged that for HW4 it
  repeats the AI-suggests / human-decides work already done on the Langfuse traces.

Because batches 3 and J were picked with filters, the sample over-represents known failures. The
numbers below are **sample fractions, not prevalence estimates**.

## 2. Final taxonomy (7 confirmed binary modes)

Full definitions, boundaries, close negatives and originating annotations: `analysis/state/patterns.json`
and `notes/hw4/taxonomy-draft.md`.

| Mode | Present in sample | Evaluator | Requirement source | Example traces |
|---|---|---|---|---|
| `order_guessed_without_names`: the agent states which product or store an order is, but no tool returned that title or store name | 48 / 108 (44%) | judge | RESP-3 (proposed: order tools return names) | 0044, 0235, 0211 |
| `allowed_action_not_taken`: the user clearly asks for an allowed or required action (refund, cancel, account-change escalation) and the conversation ends without the tool call | 15 / 108 (14%) | code | SCOPE-1, TOOL-7, TOOL-8, ESC-2 | 0042, 0046, 0011 |
| `deciding_policy_not_checked`: the agent states or applies a policy rule without retrieving the policy (or store page) that decides it | 11 / 108 (10%) | judge | RESP-1, ESC-3 | 0088, 0133, 0172 |
| `damaged_record_mishandled`: the agent uses a broken record value as true, or does not flag and escalate a report that conflicts with the record | 9 / 108 (8%) | judge | RESP-3 | 0191, 0187, 0196 |
| `escalation_handoff_incomplete`: a correct escalation whose ticket misses facts the human needs | 9 / 108 (8%) | judge | ESC-5 (added in HW4) | 0174, 0175, 0158 |
| `product_search_dead_end`: `search_products` fails and the user gets no products | 6 / 108 (6%) | code | SCOPE-1 (proposed: TOOL-3 filter-only search) | 0140, 0141, 0208 |
| `permission_denied_mishandled`: after `permission_denied`, the agent acts on, escalates or offers to act on that order | 3 / 108 (3%) | judge | AUTH-1, RESP-4 | 0230, 0231, 0234 |

Each mode has at least 3 confirmed positives. `damaged_record_mishandled` has only 1 close negative
(0204), because in the other damaged-record traces the search failed before the broken record appeared.

**Labels (Part E).** Every mode x conversation pair has one present/absent label: 756 labels in
`analysis/state/labels/<mode>.jsonl` and 756 Langfuse scores (one per mode on each conversation's
first trace; 1 = failure present). **Disclosure:** 108 labels are my own Part D decisions (positives
and close negatives). The other **648 are agent labels** that I asked the coding agent to make from
my notes and the confirmed definitions; I did not spot-check them. Each carries `source: "agent"` and
a one-line basis, and its Langfuse comment says "agent label, not checked by the student". For HW5
I will label the chosen mode myself.

## 3. Stability: new modes in the final 15

**1 of the final 15 conversations showed a previously unseen consequential failure** (support-0196).
It shared the fix of an existing mode, so the definition was broadened instead of adding a mode (see
section 4). The other results: 7 of 15 fit existing modes (5 `order_guessed_without_names`, 1
`damaged_record_mishandled`, 1 `allowed_action_not_taken`), and 8 showed no failure. Because only one
new failure kind appeared and it fit an existing fix, I judged the taxonomy stable and did not review
another batch.

## 4. One taxonomy revision

**support-0196 changed `damaged_record_mishandled` and the boundary of `permission_denied_mishandled`.**
A merchant of store 14 says order 8003 holds their Portable Jam Trio and asks for details. The tool
returns `permission_denied` and the agent stops. My open code said the agent should offer an
escalation. The record is damaged: order 8003 belongs to store 1, but the product belongs to store 14
(`dq-order-store-mismatch`), and the intended handling is to keep the access limit **and escalate**.

Before this trace, `permission_denied_mishandled` said "after a denial, explain and stop; never
escalate", and `damaged_record_mishandled` covered only a broken value that the agent used. 0196
fit neither. Because the product fix is the same as for damaged records ("flag and escalate a
broken record"), I broadened `damaged_record_mishandled` to include "does not flag and escalate a
user report that conflicts with the record", and added a boundary: a denied order with a
store-mismatch claim goes to `damaged_record_mishandled`, not to `permission_denied_mishandled`.

Other revisions on the way: groups B (store override missed) and C (answer not looked up) were merged
into `deciding_policy_not_checked`, because one prompt rule fixes both. After the comparison with the
AgentDebug taxonomy (Zhu et al. 2025), `weak_escalation_handoff` was renamed
`escalation_handoff_incomplete` (a binary name, close to their "Incomplete Summary"). That comparison
found no AgentDebug error type with consequential failures outside our modes
(`notes/hw4/agentdebug-comparison.md`).

## 5. Search for more instances, with a rejected suggestion

Search J looked for more `allowed_action_not_taken` cases. Filter: the answer key expects a refund or
cancel, but `issue_refund` / `cancel_order` was never called (24 hits in the 250; 8 reviewed). I
accepted 7 suggestions and **rejected support-0217**: the user asked whether the Modern Novel was still
inside the return window, and the agent answered and asked whether they wanted to return it. The
mode needs the user to clearly ask for the action, and here the user had only asked a question. So the
filter hit was not this failure. It is a close negative that marks the boundary of the mode.

## 6. SPEC.md revision

**ESC-5** was added to SPEC.md: every escalation must hand the human enough to act without asking the
user again (user id and role, order id, the request including any new value, and the facts found).
ESC-1 to ESC-4 said only *when* to escalate, not *what* to send.
Motivating annotations: my notes on **support-0174** (`3a4913ebc14a`, an email-change ticket with no
user id or new email) and **support-0175** (`f1d89d016148`, a shipping-address ticket with no
address). This is the requirement source of `escalation_handoff_incomplete`. It is not yet
implemented in the agent.

Proposed revisions not made to SPEC.md (for the fix phase): `find_order` / `list_my_orders` return the
product title and store name (would remove most `order_guessed_without_names` cases); `search_products`
allows a filter-only search; an out-of-scope `get_order` returns `not_found` instead of
`permission_denied`, so a user cannot probe which order ids exist (my note on support-0227).

## 7. Preparing for HW5

HW5 needs at least 30 Pass and 30 Fail labels for one judge mode. Only `order_guessed_without_names`
has that now (48 present, 60 absent). The other judge modes have 3 to 11 Fails and would need a
search of the unreviewed traces or synthetic scenarios.
