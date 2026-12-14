# HW3 progress note

Handout: homework/module-1/hw3.md. Method: scenarios/skill/SKILL.md.
Dimension plan and pilot decisions: notes/hw3-dimension-plan.md.
Agent model: gpt-4o-mini. Message writer and reviewer: Sonnet through `claude -p`.

Working agreement: the student designs and decides; the agent writes the code and
updates this note at every step. Commit and push directly on `main` (origin = d-gangz/cartwheel-homework).

## Current status (2026-12-14)

Part B, SKILL Step 6. `scenarios/pilot_scenarios.jsonl` is built (30) and passes the
course validator. NEXT: the student reviews a sample of about 8 conversations
(longest, both groups, every role, a state change, a damaged record, several styles).
Do not run the pilot before the student accepts the sample.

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
- [x] Part A: dimension plan approved (notes/hw3-dimension-plan.md), fixed vocabulary
- [x] Part B: scenarios/pilot_scenarios.jsonl (30), validated
- [ ] Part B: student accepts the conversation sample (SKILL Step 6 gate)
- [ ] Part B: scenarios/pilot-results.jsonl (reset DB, run on gpt-4o-mini)
- [ ] Part B: scenarios/pilot_review.jsonl (>=10 reviewed, >=5 confirmed failures)
- [ ] Part C: scenarios/support_scenarios.jsonl (175 coverage + 75 challenge, 5 per damaged record), validate --final
- [ ] Part C: scenarios/support_review.jsonl (15 reviewed: both groups, 3 roles, every intent)
- [ ] Part C: scenarios/monitoring_scenarios.jsonl (50)
- [ ] Part D: scenarios/final-results.jsonl (250 completed)
- [ ] Part E: reports/smoke-output.txt; traces/support_traces.json (250 scenario ids)
- Video: skipped (student's job).
