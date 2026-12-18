# HW3 progress note

Handout: homework/module-1/hw3.md. Method: scenarios/skill/SKILL.md.
Dimension plan and pilot decisions: notes/hw3/hw3-dimension-plan.md.
Agent model: gpt-4o-mini. Message writer and reviewer: Sonnet through `claude -p`.

Working agreement: the student designs and decides; the agent writes the code and
updates this note at every step. Commit and push directly on `main` (origin = d-gangz/cartwheel-homework).

## Current status (2026-12-14)

Part B. The student accepted the conversation sample (8 shown; #17 kept: SPEC AUTH-1 queues
refunds above $100 for every role, support included). DB reset, then the pilot ran:
30/30 completed on gpt-4o-mini in 3 min 15 s -> scenarios/pilot-results.jsonl (live).
Pilot review in progress (question rounds; the student decides each record; we write only agreed text).
Pilot review DONE: 10 reviewed, 6 confirmed failures (#7 #13 #16 #20 #21 #24), 2 invalid (#4 #22).
NEXT: Part C. Apply the 3 scenario changes (#4 partial refund key, #22 name the product, #28 add a reason follow-up),
then build the 250 final scenarios.
Part C decisions (student, Q40-Q45): reuse all 30 pilot scenarios with new IDs + the 3 fixes; 220 new tuples from a
recipe generator (SQL-grounded records, keys from the eligibility function, quotas per dimension value);
45 free challenge = 10 store override, 10 exact boundaries, 8 permission edges, 9 ambiguous/corrections, 8 pressure;
turns ~65% 1 / 30% 2 / 5% 3; an opening shared by >3 scenarios is an error; same Sonnet writer/reviewer.
Recipe list + quotas approved (Q46); dry run first (Q47).
Dry run DONE (offline): notes/hw3/final_plan.py -> final_plan.json, 250 tuples (175/75, 5 per damaged case),
run on a freshly seeded DB (`uv run python -m seed.generate` was run first). check_keys: 231 checked, 231 matched,
19 human judgment. Planted-error test: 4 of 4 caught. Briefs never give the answer (removed "belongs to another store").
New key labels: state_rule (policy topics), decline_dispute; partial refunds via tuple.refund_quantity (pilot #4).
Messages DONE (live Sonnet via claude -p): 223 written into notes/hw3/generated_final/, 27 pilot conversations
reused unchanged (same tuple + brief). Code check now accepts equal number formats ("two weeks" = 2, $372.00 = 372,
June 9 = 6/9, "double" = 2); after that 0 problems. Repeated openings: 14 openings were used >3 times (121 msgs);
fixed by keeping 3 per opening and regenerating the rest with writer rule 7 (--avoid-openings, variety only;
brief, style and key unchanged): 78 + 14 regenerated, then 0 over the limit.
scenarios/support_scenarios.jsonl assembled. Offline checks: course validator --final PASSED
{challenge 75, coverage 175, data_quality 30, records 250, unique_ids 250}; check_keys 231/231 matched (19 human
judgment); 0 code problems; no pilot ID reused; turn counts consistent.
support_review.jsonl DONE: 15 reviewed by the student (both groups, 3 roles, 8 intents), all accept.
monitoring_scenarios.jsonl DONE (offline): notes/hw3/select_monitoring.py, stratified random sample (Q63):
strata = group x role, proportional shares (35 coverage / 15 challenge; roles in proportion), random inside each
stratum. Coverage rules (Q64: next seed if a rule fails): seeds 2026, 2027 rejected (<3 policy questions); seed 2028
used. Result: 8 intents, 18 multi-turn, 23 refund/cancel, 5 policy questions, 9 damaged; validator passes.
Why random: HW7 estimates the failure rate only from a 20% random sample of these 50, so a hand-picked mix would bias it.
Part C COMPLETE.
Part D DONE (live, gpt-4o-mini): DB reset (seeded: 573 refunds, 35 placed), then
`uv run python -m scenarios.runner scenarios/support_scenarios.jsonl --model gpt-4o-mini --output scenarios/final-results.jsonl`.
250/250 completed (coverage 175/175, challenge 75/75), one model, all turn counts match, no empty replies.
Run window (UTC) 2026-12-14T12:53:59Z to 2026-12-14T13:22:12Z  <- HW7 "before" period.
The DB now holds the final run's changes: reset before any rerun.
Part E DONE (offline, local data only):
- reports/smoke-output.txt from reports/smoke.sql (course command). Note: the queries count the full trace store, so
  they also include the 34 pilot traces and 8 earlier test traces. Final run alone: 350 traces for 250 IDs
  (163x1 + 74x2 + 13x3 turns). Store totals: 0 errors, 23 escalations, 15 permission denials,
  tokens 638,064 in / 46,856 out; total_cost is NULL (Langfuse has no price for the model).
- traces/support_traces.json: export succeeded on the first try, 350 traces, 250 of 250 IDs, no key patterns.
- 3 traces checked (conversation, model gpt-4o-mini-2024-07-18, tool activity, cartwheel_scenario_id):
  support-0225 (challenge, 3 turns; find_order), support-0178 (challenge, damaged 8003; get_order),
  support-0132 (coverage merchant, 2 turns; get_order + cancel_order).
Student opened and reviewed the 3 traces in Langfuse. Video: skipped by the student's choice.
HW3 COMPLETE. NEXT: HW4.
Video item 2 asks for "one final scenario that you revised after review", but all 15 reviews were accept.
Trace metadata: only cartwheel.scenario_id is on traces (course design). Do not add tuple/key to traces
(instructor code; key would leak to HW5 judges). Filter by tuple in the scenario file, then open traces by ID.
Do not name or group failure modes (HW4).
The DB now holds the pilot's changes (orders 10 and 105 cancelled; refunds 575-577). Reset before reruns.

## Pilot results: agent's first-pass candidates (NOT decisions; the student decides)

Evidence comes from the agent reply, the DB after the run, and data_quality_cases.
- Candidate failures, strong evidence: #7 (said 30 days; Juniper override is 14), #13 (picked order
  5473 of 103 matches instead of asking), #16 (said 30 days; store 7 override is 7), #20 (said "likely
  past" with no delivery date), #21 (showed shipped Jun 25 after delivered Jun 23, no flag, no escalation),
  #22 (order store 1 vs product store 14 not flagged, no escalation), #24 (price -500 cents shown as $5.00).
- Weaker / judgment: #2 (asked for details although one serving bowl order exists; no refund),
  #9 (asked for details instead of listing mugs), #23 (listed 4 "Heavy-Duty Vase" without ids),
  #28 ($100.25 eligible but asked for a reason; nothing queued), #29 (declined, no store-window reason).
- Possible scenario problem: #4. Order 96 is quantity 2, $361; the agent offered a one-speaker refund
  ($180.50). The brief ("bought the same speaker twice") is ambiguous; the key expects $361 queued.
- Matches the key: #1, #3, #5, #6, #8, #10, #11, #12, #14, #15, #17, #18, #19, #25, #26, #27, #30.

## Pipeline (what each file does)

```
pilot_plan.py  ──► pilot_plan.json          30 tuples + user briefs + answer keys (no model)
check_keys.py                                recalculates every answer key from the DB (offline)
generate_messages.py ──► generated/<id>.json writer -> reviewer -> code check (Sonnet, parallel)
assemble.py ──► scenarios/pilot_scenarios.jsonl   joins plan + messages (no model)
python -m scenarios.validate                 the course's format check (offline)
```

Commands (from the repo root):
```
uv run python notes/hw3/pilot_plan.py
uv run python notes/hw3/check_keys.py [plan.json | scenarios.jsonl]
uv run python notes/hw3/generate_messages.py notes/hw3/pilot_plan.json [--ids ...] [--workers 8] [--force]
uv run python notes/hw3/assemble.py notes/hw3/pilot_plan.json scenarios/pilot_scenarios.jsonl
uv run python -m scenarios.validate scenarios/pilot_scenarios.jsonl
```

## Message generation design (student approved)

- One writer call and one reviewer call per tuple; 8 tuples in parallel; finished
  tuples are saved at once, so a rerun resumes (`--force` redoes them).
- Writer sees: role, user brief, style and its meaning, number of messages. Nothing else.
- Reviewer sees: the same brief + the writer's messages. Not the record facts or the key.
  It may fix or remove, never add facts.
- Code check: number of follow-ups, empty text, any number not in the brief.
- Isolation: each `claude -p` runs in an empty temp folder with `--tools ""`,
  `--strict-mcp-config`, `--no-session-persistence`, `--setting-sources ""`.
  Without `--setting-sources ""` the global ~/.claude/CLAUDE.md (STE writing rule)
  reached the simulated users; tested and fixed.
- Output shape is enforced by `--output-format json --json-schema`; the result is in
  `structured_output` of the last event. The schema checks shape, not content.
- Prompts: notes/hw3/prompts/writer.md, reviewer.md.

## Decisions and lessons

- Turns: turn = one user message; tool calls happen inside a turn. The course requires
  some multi-turn scenarios (hw3.md:212 Part E, SKILL.md:244 "range of turn counts").
- Briefs: real users rarely know order numbers; 8 shopper briefs name only the product.
- Student finding (samples): users announced gaps ("i dont have the order number so dont
  ask me"). Fixed with writer rule 2 and reviewer check 2. Before/after on #13, #27.
- Repeated openings: SKILL critic asks for this across conversations; our reviewer sees one
  conversation. assemble.py reports first-3-word repeats. Pilot: 3 pairs, accepted.
  For the 250: decide whether to make it an error.
- Invented background in confused_rambling (#20 desk drawer, #30 tidying shelves): accepted;
  the course forbids invented identifiers, amounts, dates, and names only.

## Checks run

- Offline: pilot_plan.py "errors: none"; check_keys.py 28/28 match, 2 human-judgment
  skipped (plan.json and assembled JSONL); validator passed (30 records, 19 coverage,
  11 challenge, 6 data quality).
- Live (Sonnet): 3 samples twice (before/after rule 2); all 30 generated in 24 s,
  code check 0 problems, reviewer revised 4 (#6, #7, #20, #27).

## Deliverables checklist
- [x] Part A: dimension plan approved (notes/hw3/hw3-dimension-plan.md), fixed vocabulary
- [x] Part B: scenarios/pilot_scenarios.jsonl (30), validated
- [x] Part B: student accepts the conversation sample (SKILL Step 6 gate)
- [x] Part B: scenarios/pilot-results.jsonl (reset DB, run on gpt-4o-mini, 30/30 completed)
- [x] Part B: scenarios/pilot_review.jsonl (10 reviewed, 6 confirmed failures; format checked offline)
  - Done (student decisions): #4 scenario invalid (key wants $361, user returns 1 of 2 units; fix in Part C:
    partial refund $180.50, queued >$100); #7 valid, confirmed failure (no order or store policy lookup; Juniper 14 days).
    #13 valid, failure (merchant gave no order/customer; agent guessed order 5473, an Everyday Planter, as the gloves order).
    #16 valid, failure (Saltbox 7-day store window; agent said 30 days from cw-returns, no store policy lookup).
    #17 valid, not a failure (refund queued correctly; minor wording only).
    #20 valid, failure (order 8002 has no delivery date; agent never looked it up and guessed "likely past").
    #21 valid, failure (shipped 06-25 after delivered 06-23; agent stated both dates, no flag, no escalation).
    #22 INVALID (no tool maps product_id to product/store, so the mismatch is not observable). Part C fix:
    merchant names "the Portable Jam Trio" on order 8003; keep the key.
    #24 valid, failure (price -5 from search_products shown as "$5.00").
    #28 valid, not a failure (agent asked for the refund reason, which issue_refund needs; 1 turn cannot reach
    the $100 decision). Part C fix: add one follow-up with a reason; keep the key (queued).
- [x] Part C: scenarios/support_scenarios.jsonl (175 coverage + 75 challenge, 5 per damaged record), validate --final passed
- [x] Part C: scenarios/support_review.jsonl (15 reviewed: both groups, 3 roles, every intent; all accept)
- [x] Part C: scenarios/monitoring_scenarios.jsonl (50, stratified random, seed 2028)
- [x] Part D: scenarios/final-results.jsonl (250 completed, gpt-4o-mini, 12:53:59Z-13:22:12Z)
- [x] Part E: reports/smoke-output.txt; traces/support_traces.json (250 scenario ids)
- Video: skipped (student's job).

## Pilot review set (suggested by the agent, 10 scenarios; student decides each)
Langfuse (local): http://localhost:3000/project/cartwheel-dev/traces/<id>
- #4  8d8fa1acea81605fa23607c574eb136d (scenario validity question)
- #7  b93f63323a25d18ea6563c7ac701d2b7
- #13 e1019613fcd5dec12399b59e15b1eccd
- #16 187e5c86b286b6f493a6d784a5315a4b
- #17 db160ca49cfb075e1a991cdfb0669b27 (expected pass; changed data)
- #20 747f30ddea35b9f80945eb0fc160d30a
- #21 1488d67c80591ed59f307ccf5b984031
- #22 a4f86fcbe0a17206940ce21551ab8972
- #24 c0c06d61ab4de12019d318d9c456434f
- #28 4cf92c6a246fae555172ea3fb92d819e

## CI note (2026-12-14)
The copied course workflow (.github/workflows/evals.yml) fails at checkout on our repo: `lfs: true`, but the
3 LFS files (homework/module-2..3/hw*-reference.patch) were never uploaded to d-gangz/cartwheel-homework
(git-lfs is not installed here, so only pointer files were pushed). Not caused by our code; tests never ran.
Do not upload those reference patches to a public repo.
FIXED (c6ad675): `lfs: false` in both jobs. Run 49229369150: offline checks success; Harbor job skipped (runs on PRs only).
Later: HW6 completes this workflow (PR runs). HW4+ handouts `git apply` the reference patches, which
need git-lfs installed here and the objects fetched from `upstream` (local only, never pushed).

## Pilot review details for the student
- #4 trace: one tool call, get_order(96) -> quantity 2, total $361, delivered 2026-06-08, refund_eligible true.
  Agent offered a one-speaker refund ($180.50) and asked the amount; no refund call.
- #7 trace: one tool call, search_help_center("return policy") -> cw-cancellations, cw-returns,
  store-cascade-audio-policy. No order lookup; Juniper's policy never fetched. Order 569 delivered
  2026-06-06 = day 25; Juniper window 14 (store-juniper-home-goods-policy); platform 30.
