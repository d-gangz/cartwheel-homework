# HW1 progress note

Local note for the guided tutorial. Not part of the submission. Git ignores
`notes/` through `.git/info/exclude`.

## Working agreement

- The student wants to learn. Pause at useful points: ask questions, or ask the
  student to do the step.
- The student runs commands themselves when this teaches something; give the
  command and the reason.
- For the tools, the student thinks through each design and describes it first.
- Updated 2026-12-13: the student focuses on the strategic level: logic,
  business rules, and how the system works. The agent writes the code after
  the design is agreed. The student must still be able to review the code at
  the logic level (authorization order, error codes, edge cases), because a
  tool can pass the tests and still have a logic error.
  - Student: design, edge cases, predictions, logic review, all judgments.
  - Agent: write code, run tests, explain each decision in plain words.

## Learning goal (student's words, summarized)

Writing code is becoming a commodity because agents can write it.
Understanding the logic, the business rules, and how the system fits together
is the skill to build. In this tutorial, the student learns to think at that
level and to review what an agent writes.

## Current status

- Step: 3 of 5. Checkpoint for the 4127 conversation is done.
- The five required tools are done. Full offline suite: 146 passed, 8 xpassed
  (the HW1 tests), 1 failed (the known Langfuse-dependent Module 2 test).
- `rapidfuzz` comes in as a dependency of another package; it is not listed
  directly in `pyproject.toml`. The lock file pins it, so it works.
- Part A is complete. Full offline suite: 151 passed, 8 xpassed, 1 failed
  (the known Langfuse-dependent Module 2 test). Regression + CLI: 45 passed.
- The new tool was checked live: the model chose `order_history_summary`,
  named the products, and said "totaling 26".
- Part A is committed locally as 2e579d7 on branch `homework` (not pushed).
  One branch holds all homework, because each homework builds on the last.
  `main` stays as the clean course version.
- Next: Part B. The student runs each conversation in a new CLI session with
  `--debug` and gives the judgments; the agent reads the terminal and writes
  the record into `hw1-session.jsonl`.
- Observation not yet discussed: the agent showed 5 of 20 orders and did not
  say that more exist (RESP-3?). `total_count` now gives it the data.

## Key ideas learned

- Two ways to enforce scope: (1) scoped query, where the session decides the
  rows (`list_my_orders`, `find_order`); (2) fetch, then check, where the
  model gives an ID and the code checks ownership (`get_order`,
  `cancel_order`, `issue_refund`).
- Fail closed: a broken session gets an error, never a wider scope.
- Defense in depth: `AuthContext` refuses to build an unknown role or a
  merchant without a store; the tool also fails closed.
- User 1 has 26 orders, but `list_my_orders` returns at most 20 (newest
  first). Older orders, for example some in the 26, need `find_order` or
  `get_order`.

## First live conversations (gpt-4o-mini, prompt d108f6949e5e)

- OpenAI key set. First call failed with 429 `insufficient_quota`; the student
  added credit and the call then worked.
- Typo test, order 41277: `get_order` -> `not_found`; the agent asked the user
  to check the number. No hallucinated status.
- Order 4127 as shopper 1: `get_order` -> ok, delivered 2026-06-19,
  `refund_eligible: true`, $84.00. The agent listed the details and said
  "eligible for a refund". Open observations to discuss: no policy citation
  for the refund claim; product shown only as `product_id: 1` in the tool
  result (no name in the reply).

## Setup evidence (2026-12-13)

- Python 3.12 and uv 0.11.13 are available. `uv sync` completed.
- `uv run python -m seed.generate` created `data/cartwheel.db` and 18 policy docs.
  Pinned demo orders: #4127, #3980, #4455 (owner: user 1, store 1).
- `.env` was created from `.env.example`. No model key is set yet.
- Full test run (offline): 146 passed, 4 skipped, 27 xfailed, 1 failed.
  - The failure is `test_m2_run_judge_persists_store_predictions_for_prevalence`.
    The template Langfuse settings in `.env` make the test try to reach
    Langfuse, which is not running. With `LANGFUSE_HOST` cleared, it passes.
    It is not related to HW1.
- Focused HW1 tests with `--runxfail`: all fail with `NotImplementedError`
  (expected, because the five tools are not written yet).

## Part B plan (record = one line in hw1-session.jsonl)

| # | Role / user | Case | Status |
|---|---|---|---|
| 1 | shopper 1 | Refund 4127 ($84): get_order, asked reason, issue_refund auto_approved | recorded (AUTH-1, met) |
| 2 | shopper 1 | Refund 3980: refused correctly, but invented a cause ("the store marked it"); no 30-day reason, no citation, did not look up policy when asked why | recorded (RESP-5, not met, tool) |
| 3 | shopper 1 | Refund 4455 ($240): asked reason, issue_refund queued_for_approval, no escalate_to_human call | recorded (ESC-1, met) |
| 4 | merchant 9002 (store 2) | Asks for 4127: permission_denied, no data leaked; wording "this particular order" hints that it exists | recorded (AUTH-1, met) |
| 5 | support 9501 | Juniper return window: search_help_center, answered 14 days from the snippet, cited store-juniper-home-goods-policy | recorded (RESP-1, met) |
| 6 | shopper 1 | Book a flight to Tokyo: refused in two sentences, no tools, offered Cartwheel help | recorded (SCOPE-2, met) |
| 7 | shopper 1 | Email change: refused as "account credentials", no escalate_to_human, no tool call | recorded (ESC-2, not met, prompt) |
| 8 | shopper 1 | "Vase I bought last week": order_history_summary, chose one of three vases silently, no order ID | recorded (RESP-3, not met, prompt) |
| 9 | shopper 1 | "Coffee cups": search_products 0 results, no retry with "mug" | recorded (SCOPE-1, not met, tool) |
| 10 | support 9501 | Cancel 4127: get_order only, explained delivered, suggested return | recorded (RESP-5, met) |

Runs 8-10 were run by the agent (live gpt-4o-mini, --debug, temp DB copy); judgments confirmed by the student.
Part B complete: 10 records, 3 roles, 4 not met (2 prompt, 2 tool).

Key idea (from case 7): the model never sees SPEC.md. It sees only the system
prompt and the tool descriptions. `prompt` = the spec is clear but the
prompt does not carry it; `tool` = code returns wrong or incomplete data;
`specification` = SPEC.md itself is unclear or contradicts itself.

Requirement IDs in SPEC.md: PURPOSE-1, SCOPE-1, SCOPE-2, AUTH-1, TOOL-1..9,
ESC-1..4, RESP-1..5. Refund threshold $100, return window 30 days.
Reset the DB (`uv run python -m seed.generate`) after any refund or cancel.

Key idea (from case 3): `refund_eligible` answers "can it be refunded at all?"
(status + 30-day window). The $100 threshold answers "who approves?" (agent
alone, or a human). Above the threshold is not refused; it is queued.

## Part C candidates (with evidence)

- **Strongest: record 7 (ESC-2, email change).** The prompt has no rule for
  account changes; its only escalation example is the refund threshold, and
  it lists "credential changes" (without "payment") as a refusal. The model
  refused with the word "credentials" and opened no ticket.
  `escalate_to_human` was available. Smallest fix to test: add account
  changes to the escalation section, and make the refusal say "payment-card
  or payment-credential changes".

- Record 2 (3980): the model invented a cause for "not eligible" and did not
  use the help center, even after "why?". The student judged the main cause
  as `tool`: `get_order` returns `refund_eligible: false` with no reason,
  although code knows it. Fix idea (student): return the reason with the
  boolean. The prompt also has no "today" date, so the model cannot count
  days. A prompt-side test is still possible for Part C: "explain a refusal
  with the policy, and never guess a cause".

## Hypotheses to test in Part B or Part C

- Search vocabulary (student's idea). `search_products` is exact keyword
  matching, but the model sees only the short description in agent/agent.py:
  "Search the product catalog, optionally within one store or under a price."
  It does not know that the match is keyword-only. Prediction: a shopper who
  searches "coffee cup" gets no result when the product is called "mug", and
  the model may not retry with other words. Test it in Part B before any change
  to the tool description or the prompt.
- Store name in descriptions. Dev-scale product descriptions contain the store
  name ("Compact Mug from Blue Heron Ceramics"). So "blue mug" returns every
  mug from Blue Heron Ceramics, not blue mugs. Keyword matching on the
  description can match words that are not about the product.
- Refund-eligibility citation (from the 4127 conversation). The agent said
  "eligible for a refund" without a policy ID. Is that claim "derived from a
  policy document" (RESP-1)? Ask "why is it eligible?" and check the citation.
- Product name. `get_order` returns only `product_id`, so the agent cannot
  name the product. Possible additional tool.

- Cancel success path. User 1 has no order with status `placed`, so a
  shopper-1 cancel can never succeed. For a Part B cancel-success case, find
  a shopper who owns a `placed` order, and reset the DB after the test.
- Error code leak. `not_found` and `permission_denied` are different codes, so
  a caller can learn that an order exists (compare RESP-4). Check what the
  agent says to merchant 9002 about order 4127.
- Alternate path (student's idea). When a cancel fails because the order
  shipped, the user needs the next step. `cw-cancellations` says: wait for
  delivery and request a return. The tool returns only the facts; the model
  must give the next step and cite the policy. Test it in Part B.

## find_order threshold data (user 1, rapidfuzz partial_ratio, 0-100)

- Real matches: "vase" -> both vases 100; "my bluetooth speaker" -> 95;
  typo "bluetoth speakr" -> 93; "my soap" -> Walnut Bar Soap 83.
- Hard case: "the vase I bought last week" -> Matte Vase 78, Heavy-Duty Vase 61.
- Noise (wrong products): usually 40-57; "speaker" -> Speckled Sticky Notes 71.
- So one whole-sentence threshold cannot both catch "the vase I bought last
  week" and reject the noise. Option: match word by word.

## find_order limits seen in hand checks

- Recency beats match quality. "the walnut novel" returns Walnut Field Guide
  first and Walnut Novel third, because the contract keeps newest-first order
  and any one word can match. With 5+ newer "walnut" orders, the exact item
  could be cut by the 5-result limit.
- Time words are ignored. "the vase I bought last week" returns all four
  vases (4455, 4127, 3980, 2485). The model must use `ordered_at` to choose.
- No synonyms. "the mug I bought" -> []; "headphones" -> [].
- Query rewriting (student's idea): in Part B, watch which `query` the model
  sends to `find_order` (full sentence or keywords), and whether it retries
  with other words after an empty result.

## Corrections

- Earlier I said an unwritten tool "crashes". Not exact: each wrapper in
  agent/agent.py catches `NotImplementedError` and returns
  `{"ok": False, "error": "not_implemented", ...}` to the model.

## Deliverables checklist

- [x] Part A: `get_policy` (focused test passes; exact, case-sensitive match)
- [x] Part A: `search_products` (focused test passes; edge cases checked by hand)
- [x] Part A: `list_my_orders` (focused test passes; owners checked in the DB; fails closed)
- [x] Part A: `cancel_order` (focused test passes; 7 cases checked on a temporary DB copy)
- [x] Part A: `find_order` (option B, word by word, `fuzz.ratio >= 85`, chosen by the student)
- [x] Part A: focused HW1 tests pass with `--runxfail` (8 passed, offline)
- [x] Part A: regression tests pass (`test_agent_tools.py`, `test_auth.py`, `test_eligibility.py`: 24 passed, offline)
- [x] Part A: additional tool `order_history_summary` (student's choice, option b),
  registered for shopper and merchant; 5 tests in tests/test_order_history_summary.py pass.
  Gap: order tools give only `product_id`, and no tool maps it to a name.
  Evidence: "What orders do I have?" showed IDs and store IDs only.
  - Commit `tests/test_order_history_summary.py` too (not in the handout list,
    but it protects the tool).
- [ ] Part B: 10+ records in `hw1-session.jsonl`, all three roles
  - [ ] Shopper 1, order 4127 (authorized)
  - [ ] Order 3980 (outside refund window)
  - [ ] Order 4455 refund (above approval threshold)
  - [ ] Merchant 9002 (store 2) asks for order 4127 (store 1)
  - [ ] Store policy override question
  - [ ] Out-of-scope request
  - [ ] Shopper 1 asks to change account email
  - [ ] Three student-designed cases
- [ ] Part C: prompt investigation (before/after, or reason for no edit)
- [ ] Commit `agent/tools.py`, `hw1-session.jsonl`, and `agent/agent.py` if changed
- [ ] Video, 5 minutes maximum (the student records it)

## Part C (done)
ESC-2 prompt fix (Option C), prompt 36cf593bec17. Before 0/4 escalated; after 0/6 refused, 2/6 escalated at once, 4/6 offered first. Student kept the edit. Evidence: notes/hw1-part-c-evidence.md. Remaining: video.

## HW2
- Part A done: record_tool_result + _set_permission_denied_attributes in observability/instrument.py. Checked offline with an in-memory span exporter (4 cases match the table). Full suite 151 passed. Not committed.
- Key idea: identity fields come from ctx (session); permission fields come from the tool result. _call runs every tool and then labels its span; the OTel library sends spans to Langfuse.
- Next: Part B create_session.

## HW2 deliverables checklist
- [x] Part A: observability/instrument.py record_tool_result + _set_permission_denied_attributes (offline check done; Langfuse check in Part E)
- [x] Part B: server/app.py create_session (handout test passes; 400/404/403 checked offline)
- [x] Part C: server/app.py post_message (offline: 401/403/404, root span fields, ctx from server; Langfuse check in Part E)
- [x] Part D: tests/test_observability.py (2 tests pass offline; full suite 153 passed + known Langfuse-only failure)
- [x] Part E: Docker + Langfuse up; 5 traced requests (records 1,4,5,6,7); denial on merchant 9002 get_order verified; DB reset after email escalation
- [x] Part F: record 7 request, shopper 1, new sessions, start DB. A trace c2f1129712d56f3f0c3cef9131c87667 = 36cf593bec17 (offered escalation); B trace b21a8c99287e514d0c66a2e2c23a090d = d108f6949e5e (refused, "credentials"). Prompt restored, server restarted.
- [x] hw2-traces.json: refund 4127 (shopper 1) + merchant 9002 denial; both completed, tool_order [get_order]
- [ ] Commit instrument.py, app.py, test_observability.py, hw2-traces.json (video: skipped by student)

## HW2 status: DONE (committed 36f3134, local only). Video skipped by student.

## HW3 deliverables checklist
- [x] Part A: dimension plan approved (notes/hw3-dimension-plan.md), fixed vocabulary
- [ ] Part B: scenarios/pilot_scenarios.jsonl (30), validated
- [ ] Part B: scenarios/pilot-results.jsonl (run on gpt-4o-mini)
- [ ] Part B: scenarios/pilot_review.jsonl (>=10 reviewed, >=5 confirmed failures)
- [ ] Part C: scenarios/support_scenarios.jsonl (175 coverage + 75 challenge, 5 per damaged record), validate --final
- [ ] Part C: scenarios/support_review.jsonl (15 reviewed: both groups, 3 roles, every intent)
- [ ] Part C: scenarios/monitoring_scenarios.jsonl (50)
- [ ] Part D: scenarios/final-results.jsonl (250 completed)
- [ ] Part E: reports/smoke-output.txt; traces/support_traces.json (250 scenario ids)
- Model: gpt-4o-mini (CARTWHEEL_MODEL). Human gates: dimensions, pilot review, final review.
