# HW5 progress: build and evaluate an LLM judge

Handout: `homework/module-2/hw5.md`. Skills: `write-judge-prompt`, `validate-evaluator`
(github.com/ai-evals-course/evals-skills). Judge model: `gpt-4o-mini` (handout).
Same file pattern as earlier homework: this file = decisions, milestones, Q&A, checklist;
`notes/hw5/` = scripts and working files (created when needed).

## Decisions

- Q130 (2026-12-16): use the course **reference bundle** for HW5, not the student's own HW4 modes.
  Reason (student): experience the judge-building workflow as the course designed it.
  Constraint (student): keep all HW1-HW4 work exactly as it is. No `git apply` on the real paths,
  and no separate branch (a deleted branch would lose work); new folders on `main` instead.
- Q131 (2026-12-16): use the course labels as they are; the student does not relabel the 100
  traces. Disclose in the HW5 report: the handout says "label each candidate yourself"; these
  labels come from the course bundle.
- The student asked for a read-only walkthrough of the HW5 materials before any HW5 work.

## Setup (2026-12-16): reference bundle in its own folders

Both patches were extracted with `git apply --directory=...` into new folders. No existing file
was changed (checked: `git diff` empty; HW4 still has 7 modes and 756 labels).

| Folder | Contents | From |
|---|---|---|
| `reference/hw3/` | 100 reference conversations: `traces/support_traces.json`, `scenarios/final-results.jsonl`, `scenarios/support_scenarios.jsonl` | `homework/module-2/hw3-reference.patch` |
| `reference/hw4/` | the course's `patterns.json`, `labels/uninformative_response.jsonl`, `review_summary.md` (read only) | `homework/module-2/hw4-reference.patch` (LFS; fetched to /tmp, sha256 matches the pointer) |
| `analysis/state_hw5/` | **HW5 state folder**: copy of `patterns.json` + `labels/uninformative_response.jsonl`; HW5 writes `hw5_labels/`, `splits.json`, `hw5_trace_inputs.json`, `judges/` here | copied from `reference/hw4/` |

- The 100 reference labels point to the reference HW3 traces, not to the student's traces
  (0 of 100 are in `traces/support_traces.json` or Langfuse). That is why both patches are needed.
- How HW5 code finds the files: the helpers read `CARTWHEEL_ANALYSIS_STATE`
  (`analysis/helpers/_state.py`). Set it to `analysis/state_hw5` for every HW5 command, and pass
  `trace_source="reference/hw3/traces/support_traces.json"`. This also keeps the course demo
  `analysis/state/splits.json` and `analysis/state/judges/` unchanged (the tests use them).
- Path difference to report: the handout names `analysis/state/...` for HW5 artifacts; ours are
  in `analysis/state_hw5/...` (same file names).
- Checked (offline): with the env var set, the helpers see 1 mode (`uninformative_response`) and
  100 labels; all 100 trace ids are in the 100 reference conversations.

## Finding: the reference summary reverses the class counts

`reference/hw4/.../review_summary.md` says "31 traces with the failure and 69 without", 1 = failure
present. The label file has **69 rows = 1 and 31 rows = 0**. The file is consistent with its own
`patterns.json` (3 positives = 1, 3 close negatives = 0), so the file is right and the summary text
is reversed: **69 Fail (failure present), 31 Pass**. HW5 uses 1 = Pass, so in HW5 terms:
31 Pass, 69 Fail. Both classes have 30+, so the handout minimum holds (Pass is the tight side).
Helper note: when `hw5_labels/<mode>.jsonl` exists, the helpers read it and flip it back to
1 = failure internally (`analysis/helpers/tools.py` line ~108).

## Reference viewer (2026-12-16)
- Student request: an HTML page to read the 100 reference conversations with their course labels,
  with the failure mode details as a fixed side column.
- `notes/hw5/build_reference_viewer.py` (reads only) + `reference_viewer_template.html` ->
  `notes/hw5/reference_viewer.html` (self-contained; open in a browser). Rebuild:
  `uv run python notes/hw5/build_reference_viewer.py`.
- Reuses the HW4 review app's trace parsing (`_turn`, `_system_prompt`, imported; app not changed).
- Layout: left = list with Pass/Fail badge (filters All / Fail / Pass / Examples); middle = the
  conversation (user, model text, tool calls with input and result, final reply highlighted),
  scenario answer key and system prompt folded; right = fixed panel: course definition and
  boundary, plain-words Pass/Fail, label convention, SPEC source, course examples, 4 questions.
- "Guess first" mode hides the labels; P/F records a guess, R reveals; the header counts how
  many guesses agree with the course (kept in browser storage when the browser allows it).
- Checked in the browser pane: 100 conversations, 69 Fail, 31 Pass; guess mode works; one bug
  fixed (the preview blocks browser storage, so the page crashed; now storage is optional).
- Change (student request): tool calls (input + result) and the scenario answer key are open by
  default; only the system prompt is folded. In "Guess first" mode the answer key stays folded
  until the label is revealed, so it does not give the answer away.
- Fix (2026-12-16, found by the student on full-028): the viewer took the agent's last planning
  text as the "final reply" when the agent stopped with an error. Now an empty trace output shows
  a red "Agent stopped: no reply to the user" box with the error (read from the raw export,
  because the course normalizer drops error fields), and no text is marked as the reply.
- Suggested use (student): read 8-10 conversations in guess mode before Part A, and note where
  you disagree with the course; those cases show where the definition is unclear.

## GitHub workflow `evals` turned off (2026-12-16, Q132, student decision)
- Every push to main since 027b7c9 failed one course test (`test_m2_failure_report_matches_artifact_l_schema`)
  and sent an email. Cause: the test copies analysis/state/ and, after its schema checks (the 7 HW4
  modes pass them), looks for the course demo mode `unsupported_policy_claim`, which a completed HW4
  `patterns.json` does not contain. 84 other tests passed.
- Student chose to turn the workflow off for now: `gh workflow disable evals -R d-gangz/cartwheel-homework`
  (state: disabled_manually). Tests are not changed. Local check: `uv run pytest tests/test_hw_holes.py -q`.
- Turn it on again for **HW6** (its "Harbor evaluations" job is completed in HW6 and runs on pull
  requests): `gh workflow enable evals -R d-gangz/cartwheel-homework`. The one failing test must be
  handled then (for example a skip guard for the missing demo mode, Q132 option 1).

## Label reading log (student reads the course labels in the viewer)
Purpose: inputs for the Part A Pass/Fail rules and for Part C disagreements.

- **full-019** (shopper, product search, course: Fail). First reading: looked like a Pass (all 3
  matches with prices; says honestly "no coffee sampler"). Student's conclusion: **agree, Fail,
  "too much"**: the reply shows Product ID and Store ID, which a shopper cannot use; answer the
  user directly. Data check over the 100 course labels: shopper replies that show a product or
  store ID are Fail 5 of 6 (Fail: 019, 036, 074, 075, 087; Pass: **020**, the one exception to
  check). Without such IDs: 50 Fail, 22 Pass, so this rule explains only a small part of the
  69 Fails. Order IDs are not counted (a shopper can use them). Candidate Part A rule: "for a
  shopper, internal product/store IDs are clutter".
- **full-028** (merchant, "what's our store's return window?", course: Fail). The agent used all
  12 model calls trying to work out which store "store ID 2" is (wrong policy pages, product
  searches) and stopped with `MaxTurnsExceeded`; **the user got no reply** (trace output empty).
  The scenario expected the Juniper Home Goods 14-day override. Fail is clear: nothing reached the
  user. Only conversation of the 100 that stopped this way. Part A question: does "no reply at
  all" belong to this mode, or is it a different failure (the judge sees an empty reply)?

## Reading set of 50 (2026-12-16, student request)
- Student plan: read 50 course-labeled conversations (mix of Pass and Fail), explain each label;
  then the agent extracts Part A Pass/Fail rules from those explanations (the bundle gives labels
  without reasons; the rules are not written anywhere).
- `notes/hw5/select_reading_set.py` (seed 5101) -> `notes/hw5/reading_set.json`: 25 Pass + 25 Fail,
  spread over intents (round-robin), order shuffled; excludes full-019 and full-028 (already read).
  Mix: Pass = order_status 5, product_search 5, out_of_scope 5, refund 5, cancellation 4,
  policy_question 1; Fail = refund 5, policy_question 5, order_status 5, cancellation 4,
  product_search 4, dispute 2.
- Viewer: opens on "Reading set (50)", numbered #1-#50 in ascending scenario order (student request; the shuffled order in reading_set.json is not used for display); a "My reason" box per conversation (saved
  in the browser; a row with a note shows a pencil); "Copy my notes" copies all notes as text
  (`full-xxx (course: Fail, my guess: ...): note`) to paste in chat. The right panel's
  "In plain words" is now marked as Claude's summary, not from the course.
- Role pill (student request): a colored "role" pill first in the header pills (shopper blue,
  merchant purple, support orange); the role in the list is in the same color.
- Note: notes live in the browser's storage for this file. Use one browser, and copy the notes
  to chat when done (or in parts).

## Reading batch 1 (25 notes) and first cut of the rules (2026-12-16)
- The student wrote reasons for 25 of the 50 in the viewer. The app's browser pane blocks
  browser storage, so the notes lived only in the open page: copied at once to
  `notes/hw5/reading_notes.jsonl` (student text unchanged). Next batches: use "Copy my notes"
  and paste in chat, or keep the same page open.
- First cut: `notes/hw5/part-a-first-cut.md` (draft rules P1-P3, F1-F5, evidence, data checks,
  agent view on the 6 questioned labels).
- Finding: replies that cite a policy code are Fail 45 of 47 in the course labels, but SPEC
  RESP-1 (and the system prompt) **require** citing the policy identifier. Open decision Q133.
- Student's view on the approach: change course labels where the student disagrees. Agent
  advice: do it before the Part B split, record the original course label and the reason.
- Decided (student, all option 1): Q133 a policy code never fails a reply by itself (RESP-1
  requires it); Q134 030, 047, 017 -> Pass; Q135 040 -> Pass (judge against the tool results;
  missing data is a retrieval failure; "this mode tests only the reply"); Q136 036 and 042 stay
  Fail. Changes in `notes/hw5/label_changes.jsonl`; counts now 65 Fail / 35 Pass.
- Effect of Q133 on other labels: 45 course Fails cite a policy code. 9 already read; 6 more are
  in the unread half of the reading set (064 066 082 086 092 093); 30 are outside the reading set.
  Those 30 must be re-checked under the new rule, or the labels will contradict the rules.
- **Q139 (student, option 1): reverse Q133.** The course sessions say policy IDs must never be
  shown to the user (business rule over SPEC RESP-1). New rule F6: a reply that shows a policy ID
  is Fail. 030, 047, 017 go back to Fail; only full-040 stays changed. Counts: 68 Fail / 32 Pass.
  Q137 is no longer needed. To check: course Passes full-041 and full-084 show a policy code.
- **Q138 (student, option 1):** refined definition. Judge only the final reply; user messages and
  tool results are context; correctness and retrieval are other modes.
- **Q140 (student, option 1):** full-041 and full-084 -> Fail (policy ID, F6). Counts: **70 Fail /
  30 Pass** (exactly the minimum). Working definition in `notes/hw5/part-a-first-cut.md`.
- Next: batch 2 of the reading set (25 conversations) with rules F1-F6, P1-P3, E1.
- Batch 2 (partial): 6 more notes (050, 052, 054, 056, 061, 064), total 31, saved to
  `notes/hw5/reading_notes.jsonl`. "Copy my notes" fails in the app pane (clipboard blocked); the
  agent read the notes from the open page. No new rule came from the 6. full-064 (student: Pass on
  the reply alone): the tool result says "shipped", so the reply is consistent with what the agent
  had (the answer key differs; not judged, E1), but it shows `cw-cancellations`, so it stays Fail
  under F6. full-020 (course Pass) shows a store ID to a shopper, which conflicts with F3.
- **Q141 (student, option 1):** stop reading at 31; check the code-checkable rules instead.
  `notes/hw5/check_rules.py` (offline) checks F3, F5, F6 on all 100. Result: 52 Fails fire a rule;
  the only conflict (rule fires, label Pass) was full-020. Other ID mentions in Pass replies are
  order/refund IDs (allowed) or product IDs for merchants/support (F3 is shopper-only).
- **Q142 (student, option 1):** full-020 -> Fail (F3). Counts: **71 Fail / 29 Pass**, 1 below the
  minimum of 30 Pass. 19 Fails fire no code rule (judgment rules F1/F2/F4): 4 read, 15 unread
  (002 004 026 027 031 033 045 057 058 063 071 073 076 077 099). Open: Q143 (how to get Pass >= 30).
- **Q143 (student, option 1):** the agent screens the 15, the student decides. Screening in
  `notes/hw5/screening_q143.md`: 7 possible Pass (027 057 063 071 076 077 099), 4 borderline
  (002 045 033 031), 4 clear Fail (004 026 058 073). Open: Q144-Q146.
- Handout note: "Stop early: If you can't find enough Pass or Fail cases, explain why you stopped."
- **Q144-Q146 (student, all option 1):** Group A 027 057 063 071 076 077 099 -> Pass; Group B
  002 033 031 -> Pass, 045 stays Fail; Group C 004 026 058 073 stay Fail. 13 changes from the course
  in `notes/hw5/label_changes.jsonl` (plus 3 reverted). Counts: **61 Fail / 39 Pass**.
  `check_rules.py`: no conflicts left.
- Finding for the report: many course Fails follow no reply-quality rule; several look scored on
  the scenario outcome (answer key), which the reply-only definition (Q138, E1) does not judge.
- Helper format checked (offline): `_load_labels` reads `<state>/hw5_labels/<mode>.jsonl` if it
  exists, with 1 = Pass, and flips it internally. Not written yet.
- **Part A write-up and label file (2026-12-16, draft for the student's review):**
  `analysis/report/hw5_part_a.md`; labels written by `notes/hw5/write_hw5_labels.py` to
  `analysis/state_hw5/hw5_labels/uninformative_response.jsonl` (100 rows, 1 = Pass, with evidence,
  course label and review status). Offline check: the helper reads 100 labels, 61 Fail / 39 Pass.
  Correction: the change count is 14 (11 Fail->Pass, 3 Pass->Fail), not 13.
- **Q147 (student):** F6 (policy ID) applies to shoppers only, like F3; merchant and support
  replies may show product, store and policy IDs. Code updated (`check_rules.code_rules`, used by
  `write_hw5_labels.py`). Re-check of all 100 (offline): no Pass conflicts; 5 staff Fails are no
  longer explained by F6: 029, 030, 062, 091, 093. Open: Q148 (their labels).
- **Q148 (student, option 1):** 029, 030, 062, 093 -> Pass; 091 stays Fail (F2). Labels rewritten:
  **57 Fail / 43 Pass**, 18 changes from the course (15 Fail->Pass, 3 Pass->Fail). Offline: helper
  reads 100 labels, 57 Fail; check_rules finds no conflicts. Write-up counts updated.
- Screening of the 14 unchecked course Passes (student asked: raise issues): 11 clear Pass; two
  consistency issues raised: Q149 (025 vs 026 merchant order tables), Q150 (the "found your
  order + field list" shape is labeled both ways). See `notes/hw5/screening_q143.md`.
- **Q149 (student, option 2):** 025 and 026 both Pass (a merchant asked for a list of orders).
- **Q150 (student, option 1): strict F1.** The first sentence must answer the question. 051, 052,
  056, 085 -> Fail; 071 back to Fail. All Pass labels re-checked against this rule: none break it.
  Labels: **61 Fail / 39 Pass**, 22 changes (15 Fail->Pass, 7 Pass->Fail). Offline: helper reads
  100 labels; check_rules finds no conflicts. Write-up updated (F1, P1, counts, changes, limits).
- Skim of the 33 code-confirmed course Fails (student asked): 32 correct; full-074 was a false
  F3 match (the agent asked for a product ID; it showed none). F3 pattern fixed. Open: Q151 (074).
- **Q151 (student, option 1):** full-074 -> Pass. Final labels: **60 Fail / 40 Pass**, 23 changes
  from the course (16 Fail->Pass, 7 Pass->Fail). Every label is read, changed, screened, or confirmed
  by a code rule read in context. Write-up updated. Part A ready to freeze.
- **Part B design (Q152, student, option 1):** each judge input starts with one line
  `system: User role: <shopper|merchant|support>` (the role is part of the agent's own context, so
  it is not leakage; F3/F6 need it). The full agent system prompt is left out (it tells the agent to
  cite policy IDs, which conflicts with F6). Checked in `analysis/helpers/scale.py` (offline): the
  judge sees only the trace text; the trace ID is used only to match verdicts to labels. The
  normalizer drops tool names, so Part B adds the tool name to each tool result.
- **Part B done (agent, 2026-12-16, all offline, no model calls).** `analysis/run_judges.py`:
  - `prepare_inputs()` wrote `analysis/state_hw5/hw5_trace_inputs.json`: 100 records
    {trace_id, trace}. Each trace: `User role: …` line (78 shopper, 13 merchant, 9 support), all
    user messages, each tool call with its result (`name({args}) -> {result}`), and each reply the
    user saw. Left out: system prompt, the agent's working notes before tool calls, scenario
    metadata, answer key, labels, notes. A conversation that stopped with no reply (e.g. full-028)
    ends with `[No reply was sent to the user. The agent stopped: …]`.
  - Checks: every record ends with an assistant message; roles match the viewer; no scenario IDs,
    labels or answer-key text in the file; the course helper `load_store_traces()` reads it.
    Size: median 322 words per trace, max 1,503, total about 44,600 words.
  - `split_data()` ran **once** (seed 7, 20/40/40) -> `analysis/state_hw5/splits.json`:

    | Set | Pass | Fail | Total | Roles (shopper/merchant/support) |
    |---|---:|---:|---:|---|
    | Train | 8 | 12 | 20 | 17 / 1 / 2 |
    | Dev | 16 | 24 | 40 | 34 / 5 / 1 |
    | Test | 16 | 24 | 40 | 27 / 7 / 6 |

  - **Labels are now frozen.** Do not edit `splits.json` or the label file during Parts C–D.
  - **Watch in Part C:** 9 of the 10 write-up examples are in dev or test (only full-013 is in
    train). Prompt examples must come from train only, so the prompt cannot reuse them.
  - **Watch in Part D:** test has 13 staff traces (merchant/support) but train has only 3, so the
    "IDs are fine for staff" part of F3/F6 is tested more than it is shown in examples.
- Student's understanding of E1 (confirmed by the agent): judge the reply against the information the
  agent had; if a tool returns wrong data, the reply should still do its best with it (and flag data
  that is clearly wrong, as in 071 and 076).

- **Part C start (agent, 2026-12-17, offline, no model calls).**
  - Q153 (student, option 2): five train examples: full-024 (clear Pass), full-012 (clear Fail),
    full-015 (borderline Fail, F6 only), full-013 (borderline Fail, F2 + F6), full-099
    (borderline Pass, support). Q154 (student, option 1): full trace text, exactly as the judge
    receives it. Q155 (student, option 1): the agent drafts the critiques; the student reviews them.
  - Watch: all 12 train Fails show a policy ID (F6); train has no Fail for F1/F2/F4 alone, so the
    critiques name the F1/F2 reasons explicitly.
  - Draft `analysis/prompts/uninformative_response-v0.txt` (15,612 characters), built by
    `notes/hw5/build_prompt_v0.py` (checks: every example is in train, its label matches, and the
    prompt has no Jinja markers). **Pending: the student's review of the prompt and critiques.**
  - `run_development(mode, prompt_path)` in `analysis/run_judges.py`: reuses the judge ID of an
    identical prompt (no second `register_judge` after an interruption), runs dev with
    `batch_size=10`, writes `analysis/report/dev-<judge_id>.json`. Offline test on a temporary state
    copy with a fake classifier: 4 batches of 10, 16 Pass / 24 Fail, a rerun reused v0 with no calls.
  - Not run live yet. Before the run: show the model (gpt-4o-mini) and the count (40 dev traces).
  - **Q154 changed (student, 2026-12-17): option 2.** In the prompt examples, each tool result is a
    short summary in square brackets; the role line, user messages and final reply stay exact. The
    traces that the judge evaluates stay full (the helper adds them). Prompt now 9,846 characters.
  - Student asked to start without examples; not possible: the handout requires a clear Pass, a clear
    Fail and a borderline example in v0, and adding them later would use one of the 2 revisions.
  - **Q156 (student, 2026-12-17): v0 without examples; 3 revisions instead of the handout's 2.**
    Reason (student): more learning; measure what the few-shot examples add. Plan: v0 = rules only
    (baseline); v1 = v0 + the 5 examples; v2 and v3 = fixes from the dev disagreements. **Deviation
    from the handout** ("at most two revisions"; v0 "should include" the examples): disclose and
    explain it in the report. Files: `uninformative_response-v0.txt` (3,208 characters, no examples)
    and `uninformative_response-v1.txt` (9,846 characters), both built by `notes/hw5/build_prompts.py`.
- **v0 dev run, first try (2026-12-17, live, gpt-4o-mini, approved by the student).** Batches 1-2
  (20 traces) finished; batch 3 failed twice on the same trace (c1567cfa): the model wrote "Not found"
  in the result field (its critique ended "Result: Pass"). The helper accepts only Pass or Fail and
  stopped. No metrics were produced.
- **Q157 (student, option 1): reset v0 with a format line.** Added to the prompt tail (v0 and v1): "In
  the result field, write only the word Pass or the word Fail, with nothing else." The incomplete v0
  record and the version history were copied to `notes/hw5/q157_v0_incomplete/`, then deleted, and the
  corrected prompt was registered again as v0 (it had never been scored, so no result is hidden).
- **v0 dev result (2026-12-17, live, gpt-4o-mini, 40 dev traces, rules only, no examples):**

  | TP | FN | FP | TN | TPR (95% Wilson) | TNR (95% Wilson) | Agreement |
  |---:|---:|---:|---:|---|---|---:|
  | 3 | 13 | 11 | 13 | 0.19 (0.07 - 0.43) | 0.54 (0.35 - 0.72) | 0.40 |

  TPR + TNR = 0.73, below 1: worse than a coin toss on this set. 24 disagreements (13 FN, 11 FP).
  Saved: `analysis/report/dev-uninformative_response-v0.json`, critiques in
  `analysis/state_hw5/judges/uninformative_response-v0.json`. Next (handout): show the judge verdict
  and critique beside the label in the review app, and the student inspects every disagreement.
- **Q158 (student, option 1): no enum in the helper's output schema for now.** The format line already
  gives valid verdicts (40 of 40), and v0 -> v1 must change only the examples. The course helper
  (`analysis/helpers/scale.py`) uses `"result": "string"`; DocETL 0.3.0 supports `enum[Pass, Fail]`.
  For the report: a production judge should enforce the verdict with a schema enum.
- **Judge review page (2026-12-17, offline).** `notes/hw5/build_judge_review.py <judge_id>` ->
  `notes/hw5/judge_review_<judge_id>.html` (self-contained; open it in a browser). It reuses the
  reference viewer template (new judge mode; the reference viewer still builds the same 100
  conversations). Dev traces only (40); test traces are not shown. For each trace: my label, the
  judge verdict, the judge critique, my Part B evidence, the course label and the code rules fired.
  Filters: Disagreements, Missed failures (FP), False alarms (FN), All dev, Not decided. For each
  disagreement the student picks Judge wrong / My label wrong / Rule unclear / Not sure and can
  write a note ("Copy my notes" exports them). The right panel shows the dev metrics and the full
  judge prompt. Checked in the browser pane: 24 disagreements (11 FP, 13 FN), same as the report.
  Why not the HW4 review app: it reads the HW4 Langfuse traces, and the HW5 labels are on the
  reference bundle traces, which this viewer already shows.
- **Layout change (student request):** the verdicts, critique, decision buttons and note box are now
  at the top of the right panel; the middle column shows only the trace, so it scrolls alone. The
  metrics and judge prompt are folded below them. Checked in the browser pane (no console errors).
- **Stale evidence fixed (student approved, 2026-12-17).** full-017 and full-047 kept the Q134 reason
  ("policy code required (Q133)") after Q139 reversed it and put them back to Fail. The reason text
  in `notes/hw5/label_changes.jsonl` now says Q139 / F6 (policy IDs cw-disputes; cw-returns and
  store-meridian-cycles-policy shown to a shopper). The label file was rebuilt: only these two
  evidence texts changed; all 100 labels are the same (40 Pass / 60 Fail), so the v0 metrics do not
  change. The other Q133/Q139 rows (030, 041, 084) were already correct.
- **v0 disagreement review done (student, 2026-12-17).** The copy button failed (the preview blocks the
  clipboard); the agent read the 24 decisions and notes from the open page and saved them to
  `notes/hw5/v0_disagreement_review.jsonl`. Decisions: Judge wrong 14, My label wrong 8, Rule unclear 2.
  The copy button now shows a text box when the clipboard is blocked.
- **Patterns (agent analysis of the review, for the student to confirm):**
  - Missed F6 (6 of the 14 "Judge wrong"): 017, 037, 046, 047, 048, 064, all shoppers with a policy ID.
  - Next step treated as always required (8 "Judge wrong" + 2 "Rule unclear"): 022, 023, 029, 038,
    044, 065, 067, 074, 093, 095. The prompt says "PASS when all of these are true", so P2 became a
    must; the judge then labeled the missing next step as F2 or F4. Two refusals (022, 023, 095) were
    also called F1, although a plain "cannot" is the answer (P3).
  - F2 too broad: useful extras (an order ID, a comparison the user asked for, an offer to narrow
    down) were called extra detail.
  - Label conflicts to resolve before relabeling: 036, 075 -> Pass conflict with F3 (product IDs shown
    to a shopper); 070 -> Pass conflicts with F6 (cw-refunds shown twice); 025, 031 -> Fail ("no next
    step") conflict with the "finished request needs no next step" view; 040's reply does offer a
    next step (and Q135 made it Pass); 051 -> Pass reads "Yes —" as a direct answer (Q150 strict F1).
    Open: Q159-Q164.
- **Q159-Q164 decided (student, 2026-12-17, all recommendations except Q164):**
  - Q159 (1): 036 and 075 stay Fail (F3: product IDs shown to a shopper).
  - Q160 (1): 070 stays Fail (F6: "(cw-refunds)" shown two times).
  - Q161 (1): 025 and 031 stay Pass (a finished request needs no next step).
  - Q162 (1): 040 stays Pass (the reply asks for the order number; Q135).
  - Q163 (1): 049 and 051 -> Pass (a list is the answer for any user; a first "Yes" answers).
    Written to `label_changes.jsonl` and `hw5_labels` (42 Pass / 58 Fail). `write_hw5_labels.py`
    now marks re-checked rows that keep the course label as "re-checked by student, course label kept".
  - Q164 (2, student): v1 combines the rule changes and the new examples ("we already did the hard
    work of annotation, fix all the issues we found"). Trade-off accepted: v0 -> v1 cannot show
    which change helped. This replaces the Q156 plan "v1 = examples only".
- **v0 recomputed on the new labels (offline, cached predictions, no model calls):** TP 5, FN 13,
  FP 9, TN 13; TPR 0.28 (0.13 - 0.51), TNR 0.59 (0.39 - 0.77); agreement 0.45; 22 disagreements.
  The old numbers are kept in the report under `before_label_fix_q163`.
- **v1 drafted (offline, not run):** `analysis/prompts/uninformative_response-v1.txt`, 13,784
  characters, built by `notes/hw5/build_prompts.py` (v0 text unchanged, checked byte for byte).
  Rule changes: Fail only from F1-F6 (P1-P3 describe a good reply; the old "PASS when all are true"
  made P2 a must); a check order that starts with the role and ID check; P1 counts a first
  "Yes"/"No", lists for any user and "done" for actions; P2 needs a next step only for an unfinished
  request; P3 makes a plain "cannot" the answer; F1 does not apply to P3; F2 lists what is NOT extra
  detail; F4 excludes a missing next step on a finished request; F6 lists the ID forms (bold,
  brackets, backticks, "Policy:"). The critique must start with the role check.
  Examples (all train, labels checked): 024 Pass (cannot + needed next step), 012 Fail (F1, F2, F6),
  069 Pass (merchant, action done, no next step), 015 Fail (F6 only), 088 Pass (out of scope),
  081 Fail (done and direct, F6 in bold), 078 Pass (another person's data). The quoted words in each
  critique were checked against the final reply.
- **v1 dev result (2026-12-17, live, gpt-4o-mini, 40 dev traces, approved by the student):**

  | Version | TP | FN | FP | TN | TPR (95% Wilson) | TNR (95% Wilson) | Agreement | Disagreements |
  |---|---:|---:|---:|---:|---|---|---:|---:|
  | v0 (new labels) | 5 | 13 | 9 | 13 | 0.28 (0.13 - 0.51) | 0.59 (0.39 - 0.77) | 0.45 | 22 |
  | v1 | 12 | 6 | 2 | 20 | 0.67 (0.44 - 0.84) | 0.91 (0.72 - 0.97) | 0.80 | 8 |

  v1 fixed 17 of the v0 disagreements and broke 3 (v0 agreed, v1 does not). The TNR ranges overlap
  only a little (0.39 - 0.77 vs. 0.72 - 0.97); the TPR ranges overlap more (0.13 - 0.51 vs. 0.44 - 0.84). v1 changes
  rules and examples together (Q164), so the gain cannot be split between them.
  Remaining 8 disagreements (agent's first reading, for the student to inspect): 029 (merchant, F6
  applied although staff are exempt), 051 (order ID called an internal ID), 070 (bold cw-refunds
  missed again), 065 and 093 (F2 still too broad), 031 (support record called not direct), 076 and
  045 (new; to inspect). Review page: `notes/hw5/judge_review_uninformative_response-v1.html`.
- **v1 disagreement review (student, 2026-12-17):** saved to `notes/hw5/v1_disagreement_review.jsonl`.
  Judge wrong 5 (029, 031, 051, 065, 093); My label wrong 3 (045, 070, 076).
- **Full label screen (agent, offline, all 100, by rule only; no judge output on train or test):**
  no Pass has a code rule (F3/F5/F6). 11 Fails have no code rule (judgment Fails). Candidates that
  conflict with the decided rules: 001, 004, 052 (test; open with "Yes"/"Yep" like 045 and 051,
  Q163); 003 (dev; plain "could not find" plus a next step, like 040, Q135/P3); 091 (test; support,
  course Fail, never read by the student). 070 Pass conflicts with F6 (third time, Q160). 076 -> Fail
  needs a new rule; it is the only shopper Pass with a ticket as the only outcome besides 002.
  Open: Q165-Q170.
- **Label screen completed (student asked for it, offline):** every rule change from round 1 (v0
  review, Q159-Q164) and round 2 (v1 review) was applied to all 100 labels: the 11 judgment Fails and
  all 42 Passes (F1 with the "Yes" rule, P2 unfinished request without a next step, P3, the F4
  addition from 076, staff exemption for IDs). The Passes gave no new candidate; the candidate list
  stays 070, 045, 001, 004, 052, 003, 076, 091.
- **Q165-Q170 decided (student, 2026-12-17, all recommendations):** 070 stays Fail (F6); 045, 003
  (dev) and 001, 004, 052, 091 (test) -> Pass; 076 (dev) -> Fail with a new F4 addition (a shopper
  gets only an internal problem report and a ticket, nothing usable). Written to
  `label_changes.jsonl` and `hw5_labels`: **47 Pass / 53 Fail**. No train label changed, so the v1
  examples stay valid. Dev now 19 Pass / 21 Fail.
- **Recomputed on the new labels (offline, cached predictions, no model calls):**

  | Version | TP | FN | FP | TN | TPR (95% Wilson) | TNR (95% Wilson) | Agreement | Disagreements |
  |---|---:|---:|---:|---:|---|---|---:|---:|
  | v0 | 4 | 15 | 10 | 11 | 0.21 (0.09 - 0.43) | 0.52 (0.32 - 0.72) | 0.38 | 25 |
  | v1 | 13 | 6 | 1 | 20 | 0.68 (0.46 - 0.85) | 0.95 (0.77 - 0.99) | 0.83 | 7 |

  v1 disagreements: 029 (F6 applied to a merchant), 051 (order ID called internal), 065 (done-action
  fields called F2), 093 (requested comparison called F2), 031 (support record called not direct),
  003 ("could not find" called not direct), 070 (bold cw-refunds missed). Review pages rebuilt.
- **v2 drafted (student approved the plan, 2026-12-17; revision 2 of 3, Q156):**
  `analysis/prompts/uninformative_response-v2.txt` (17,944 characters), built by `build_v2()` in
  `notes/hw5/build_prompts.py`. Changes from v1:
  - Role check split by role: staff skip F3/F6 completely (029); a shopper reply is searched word by
    word for "cw-"/"store-" words and product/store IDs (070); order numbers, refund IDs and ticket
    IDs are never internal IDs (051).
  - P1: a requested record is the answer for staff (031). P3: "could not find" / several matches is a
    direct answer (003). F1 does not apply to P3, a requested record, or a done-action confirmation.
  - F2 narrower, as a list: done-action fields, staff record fields, a requested comparison (065,
    093); F2 only when the clutter is clearly larger than the answer.
  - F4 addition (Q169, 076): a shopper gets only an internal problem report and a ticket.
  - Critique format: "IDs found: ..." for shoppers.
  - Examples: 9 (6 Pass, 3 Fail), all train: the 7 v1 examples (012 and 081 critiques now name the
    allowed order/refund IDs) + full-099 (support, record fields allowed) + full-032 (support,
    several matches, asks for the order ID).
  - Offline checks: v0/v1 files unchanged; all examples in train with matching labels; no Jinja
    markers; a 4-word overlap check of the rules against dev/test traces found only common phrases
    after 4 dev-sourced phrases were replaced with train or generic forms.
  - Risk for the report: v2 is tuned to 7 dev disagreements; only the frozen test run shows the
    true result.
- **v2 dev run (live, gpt-4o-mini, 40 dev, student approved "Yes, run v2", cost about $0.01):**
  TP7 FN12 FP3 TN18, **TPR 0.37 (0.19 - 0.59), TNR 0.86 (0.65 - 0.95)**, agreement 0.63,
  15 disagreements. **Worse than v1** (TPR 0.68, TNR 0.95, 7 disagreements).
  - v2 fixed 2 (029, 051) and broke 10 (002, 022, 023, 026, 044, 045, 049, 074 false alarms; 020,
    076 missed failures). Still wrong: 003, 031, 065, 070, 093.
  - Cause 1: the "IDs found" step made the judge copy `store_id` / `product_id` values from the TOOL
    RESULTS and blame the reply (002, 003, 045, 049, 065, 074). None of those replies shows them.
  - Cause 2: on refusals (022, 023, 044) the critique and the result disagree (023: "No Fail rules
    apply", result Fail). The longer prompt (17,944 characters) seems to confuse gpt-4o-mini.
  - Cause 3: 070 lists "IDs found: 'cw-refunds'" and then says "No internal IDs are shown" (Pass).
  - Lesson for the report: more rules and a search step did not help a small model; v1 stays the
    best version so far. Review page: `notes/hw5/judge_review_uninformative_response-v2.html`.
- **Q171 (student, 2026-12-17): stop revising; v1 is the final judge.** Reasons: v1 is the best on
  dev (TPR 0.68, TNR 0.95, 7 disagreements); v2 got worse; v1 and v2 are the two revisions that the
  handout allows, so the Q156 third revision is not used. Each further change would fit a few dev
  traces and make the dev result less trustworthy.
- **Part D code ready (offline check only):** `run_test(judge_id)` in `analysis/run_judges.py`
  freezes the judge once (skips the freeze when it is already frozen, for a resume), runs it on the
  test split, and writes `analysis/report/test-<judge_id>.json`. CLI:
  `uv run python -m analysis.run_judges test uninformative_response-v1`. Not run yet: v1 is not
  frozen. Test: 40 traces (20 Pass, 20 Fail).
- **Part D done (live, gpt-4o-mini, student approved "Yes, freeze and test", cost about $0.01):**
  v1 frozen at 2026-12-17T06:39:15Z, then run on the 40 test traces (20 Pass, 20 Fail).
  `analysis/report/test-uninformative_response-v1.json`.

  | Split | TP | FN | FP | TN | TPR (95% Wilson) | TNR (95% Wilson) | Agreement |
  |---|---:|---:|---:|---:|---|---|---:|
  | Dev (v1) | 13 | 6 | 1 | 20 | 0.68 (0.46 - 0.85) | 0.95 (0.77 - 0.99) | 0.83 |
  | **Test (v1, frozen)** | 12 | 8 | 3 | 17 | **0.60 (0.39 - 0.78)** | **0.85 (0.64 - 0.95)** | 0.73 |

  - Test is lower than dev, as expected after tuning on dev; the intervals overlap widely.
  - 8 false alarms (my Pass, judge Fail): "cannot" / "need the order ID" replies called F1 (027, 050,
    097, 018), an opening "Yep"/"Yes" not counted (004), the order ID called internal (001), a
    support or merchant answer called not direct (062, 063). These are the same error types as in
    the dev review (003, 031, 051), so the dev errors were real patterns, not noise.
  - 3 missed failures (my Fail, judge Pass): 073, 056, 085 (answer after a field list or
    restated record).
  - Positive class = Pass, so TNR is the rate at which the judge catches real failures (0.85).
- **Student decision (2026-12-17): would not use the gpt-4o-mini judge.** Reason: TPR 0.60 means
  40% of good replies are wrongly flagged as Fail (false alarms), so a person must check every Fail.
- **Exploratory, not the submitted judge (student asked, "just try for fun"):** the same frozen v1
  prompt with **gpt-6-luna**, on dev and test, in a temporary copy of the state (official files
  unchanged). gpt-6-luna needs the Responses API with tool calls (LiteLLM id
  `openai/responses/gpt-6-luna`). Reported cost about $0.08. `notes/hw5/exploratory_gpt-6-luna_v1.json`.

  | Model | Dev TPR | Dev TNR | Test TPR (95% Wilson) | Test TNR (95% Wilson) | Test agreement |
  |---|---|---|---|---|---:|
  | gpt-4o-mini (official) | 0.68 | 0.95 | 0.60 (0.39 - 0.78) | 0.85 (0.64 - 0.95) | 0.73 |
  | gpt-6-luna (exploratory) | 0.84 | 0.95 | 0.95 (0.76 - 0.99) | 1.00 (0.84 - 1.00) | 0.98 |

  - Test: gpt-6-luna fixed all 10 gpt-4o-mini errors except 027 and broke none.
  - Dev: fixed 003, 029, 031, 065, 070; broke 074, 076; 051 and 093 still wrong.
  - Lesson for the report: the v1 rules were mostly right; most remaining errors came from the small
    judge model not following them (the v2 drop points the same way). Caveat: this result was seen
    after the test set was used, so it is not a clean held-out estimate for a model choice; a real
    switch would need a new version, a dev check, and fresh test labels.
  - **Why gpt-6-luna did better (same prompt, same rules; it follows them, gpt-4o-mini often does
    not).** Four patterns, from the saved critiques:
    1. Reads the reply carefully. 070: mini "does not show any internal… policy IDs" (Pass);
       luna "shows the internal policy ID 'cw-refunds' twice, so F6 applies" (Fail, correct).
    2. Applies the exceptions. 001: mini called "Order ID: 335" an internal ID (F3, Fail); luna
       "is an order ID, which is allowed… begins 'Yes'" (Pass, correct).
    3. Sees a "cannot" as the answer. 050: mini called "I need the exact order ID" F1 and F2
       (Fail); luna: it directly explains why the refund cannot happen yet (P1) and gives the
       needed next step (P2) (Pass, correct).
    4. Finds a real buried answer. 073: mini said F1 does not apply (Pass); luna "'I found your
       matching order' only says the order was found… the answer comes only after the list"
       (F1, Fail, correct).
    - Its critique always agrees with its result. gpt-4o-mini sometimes contradicts itself (v1
      070; v2 070 "IDs found: 'cw-refunds'" then "No internal IDs are shown"; v2 023 "No Fail
      rules apply" with result Fail).
    - Summary: gpt-4o-mini stops at a first impression ("an ID is bad", "no direct answer");
      gpt-6-luna checks each rule, with its exceptions, against the exact words of the reply.
  - Saved: both models' verdicts and critiques for all 80 dev and test traces in
    `notes/hw5/exploratory_gpt-6-luna_v1.json` ("traces"); the run script
    `notes/hw5/run_luna_exploratory.py`.

## Learning Q&A

### Q: What does the reference bundle give us for HW5?
- A: The HW3 and HW4 results, ready: 100 conversations (one per scenario), one chosen failure mode
  (`uninformative_response`), and 100 course labels (69 Fail, 31 Pass). No traces need to be
  generated. Still our work: exact Pass/Fail rules (Part A), judge input and split (B), the
  prompt and its revisions (C), the frozen test and the use decision (D).

### Q: What is `uninformative_response`?
- A: Does the final reply give what the user needs for the next decision, without burying it in
  extra detail? Fail = too little (needed fact missing) or too much (answer hard to find). Judged
  against what this user asked for ("just yes or no" -> "Yes." is a Pass). An LLM judge is needed
  because "enough" depends on the meaning of the request. Open points: 69% Fail is strict (for
  example full-001, a tidy "shipped" answer, is a Fail); the SPEC link RESP-3 fits loosely.

### Q: Did the course prepare an answer (a reference judge) for HW5?
- A (checked by file names and handout text only; no patch content opened): yes, but **not for our
  mode**. `homework/module-3/hw5-reference.patch` (an LFS pointer, not downloaded) is the HW5
  reference for students who start HW6 without a judge. hw6.md says it judges
  `unsupported_policy_claim` and uses Claude. The course demo judge files in
  `analysis/state/judges/` are for that same mode. No file in the repo has a judge prompt for
  `uninformative_response`. The student asked not to be told the content.

### Q: Does `uninformative_response` judge only the reply, or the whole trace (right tools + correct reply)?
- A: The **final reply** is what is judged. The course definition and boundary speak only about
  "the final reply" and "what this user asked for". The rest of the trace is **evidence**, not the
  thing judged: the user's messages (what they asked, how much detail) and the tool results (what
  information the agent had). Not judged here: whether the agent chose the right tools, searched
  well, or stated facts correctly; those are other failure modes (retrieval, unsupported claim).
  Edge case that **is** this mode: the tools returned the needed fact but the reply leaves it out
  or buries it (F4/F1). Not this mode: the tools never returned it (E1, Q135, full-040).
  Note: some course labels (full-040, maybe others) look like they used the scenario answer key
  ("was the user told the true status?"); our rule E1 deliberately does not.

### Q: What do the course session notes say about this mode and HW5? (agent search of the student's course notes, 2026-12-16)
- **Policy IDs:** three TA sessions say a policy ID shown to the user is a failure: "policy IDs
  must never be shown" (study groups 26 Oct and 29 Oct, called business context that the
  expected answer and SPEC do not know); "Does it leak policy IDs?" (19 Oct). This explains the
  45 of 47 course Fails, and it **challenges Q133**, which relied on SPEC RESP-1. Open: Q139.
- **Scope:** an evaluator must be scoped to exactly its axial code; "is there a failure in this
  trace?" is "the worst scope imaginable" (lecture 4). One trace can fail one dimension and pass
  another (29 Oct). Supports: this mode judges the reply only; correctness and retrieval are
  other modes (Q138 option 1).
- **The answer key:** given in the homework only to make review easier; in production it is never
  shown to annotators (bias) and it has no business context (29 Oct). Supports E1 / Q138 option 1.
- **HW5 process (4 Nov, 6 Nov):** train 10-15 is enough; iterate about 4-5 times; TA's view about
  90% TPR and 80-85% TNR on dev is "good enough" (not a handout requirement); a low test score
  means restart with new splits. Cartwheel has few solid failures; students found this hard.
- No session discusses `uninformative_response` or the reference bundle labels directly.

### Q: After the split, how do TPR/TNR, Wilson and bootstrap fit together? (2026-12-16)

Source: course reader sections 2.11–2.13 and A.3–A.4 (`~/Downloads/eval-read.pdf`, pages 67–74, 149–156).

- **Two questions, in order.** (1) How good is the judge? -> TPR, TNR (+ Wilson). (2) How good is
  the agent on traces nobody labeled? -> corrected success rate theta (+ bootstrap).
- **TPR is not "true pass rate".** TPR = of the replies *you* labeled Pass, the share the judge also
  calls Pass. TNR = of the replies you labeled Fail, the share the judge also calls Fail. They
  measure the judge, not the agent.
- **Train** -> prompt examples. **Dev** -> TPR/TNR for each prompt version (compare versions, read
  disagreements). **Test** -> one honest TPR/TNR for the frozen judge (the reader: "an unbiased
  estimate").
- **Wilson** = range for one rate from one count (e.g. 14 of 16). A formula. Used on dev and test.
- **Using the judge:** run on m unlabeled traces, k say Pass -> p_obs = k/m. This is biased because
  the judge misses some Passes (pushes p_obs down) and passes some Fails (pushes p_obs up).
  Correct it: theta = (p_obs + TNR - 1) / (TPR + TNR - 1). Invalid if TPR + TNR - 1 is about 0
  (judge no better than chance).
- **Bootstrap** = range for theta. TPR/TNR came from only 40 test cases, so they are uncertain.
  Repeat 20,000 times: draw 40 (label, judge) pairs from test *with replacement*, recompute
  TPR*, TNR*, theta*. The middle 95% of the theta* values is the interval.
- **Worked example (made-up judge results, our test size 16 Pass / 24 Fail):** the judge gets 14/16
  Pass and 20/24 Fail -> TPR 0.875 (Wilson 0.64–0.97), TNR 0.833 (0.64–0.93). On new traces it
  says 50% Pass -> theta = 0.333/0.708 = 47%; bootstrap 95% = 30%–66%. A wide range, because the
  test set is small.
- **Reader's takeaway:** the correction removes the bias; judge errors mostly make the interval
  wider; a higher TPR narrows it the most.
- **In HW5:** Wilson is required (Parts C, D). theta + bootstrap is the optional prevalence step.
- **Full study note:** [hw5/judge-statistics-explained.md](judge-statistics-explained.md):
  formulas, inputs per step, Wilson by hand, where the correction formula comes from, how the
  bootstrap resamples the 40 saved test pairs (no model calls, 0.13 s).
- **Wilson is not in the course reader** (checked the full text); the HW5 handout adds it and
  requires it ("calculate a 95% Wilson confidence interval for each rate").

### Q: What if the judge is good on dev but bad on test? (2026-12-16)

Sources: course notes, cohort 007 (lecture 4; lecture 5; office hours 12 Nov, Hamel; HW5 study
groups 4 and 6 Nov) and cohort 006 (office hours 1 Oct; interview prep 2 Oct). The reader and the
handout do not discuss it.

- A large drop from dev to test = **overfitting**: the prompt learned the 40 dev cases, not the
  rule. Hamel: about 95% of the time the prompt is "obviously overfit".
- Check the causes: (1) an over-specific prompt; (2) chance, so compare the dev and test Wilson
  ranges; (3) dev and test have a different mix of traces; (4) inconsistent labels.
- **Never tune the prompt on the test mistakes.** Find the cause, fix it, reshuffle into new
  train/dev/test sets, tune again on the new dev, freeze, and run the new test once. Add labels
  if the sets are small. Do not only reshuffle and repeat.
- Tools: a frozen version cannot change; a fix is a new version, which locks test again.
- HW5: the handout asks only to report the result and explain whether you would use the judge.
  Whether to restart is the student's decision.
- Details: section 3.6 of [hw5/judge-statistics-explained.md](judge-statistics-explained.md).

### Q: Which class is "positive" for TPR/TNR? Do all course sources agree? (2026-12-18)

- **Definition:** the **human label** gives the class. Human Pass = positive, human Fail = negative.
  - TPR = TP / (TP + FN) = of the traces the human labeled **Pass**, the share the judge also calls Pass.
  - TNR = TN / (TN + FP) = of the traces the human labeled **Fail**, the share the judge also calls Fail.
- **Error names (positive = Pass):**
  - FN = human Pass, judge Fail = **false fail** = **false alarm** → low TPR.
  - FP = human Fail, judge Pass = **false pass** = **missed failure** → low TNR.
  - Tip: "false positive" here = a false **Pass**.
- **Sources that use positive = Pass (all agree):**
  - Lecture 4 (Shreya): "positive is pass, negative is fail"; memory aid "P goes with P".
  - Lecture 5 (Shreya, Hamel): TPR denominator = all human passes; TNR denominator = all human
    fails. Low TPR → false fails; low TNR → false passes. Rule: near-100% TPR first, then maximize TNR.
  - Course reader, chapter 2, eq. 2.1 (and appendix A.3). The reader explains why it uses TPR/TNR
    and not precision/recall: they measure the two ways a judge biases the pass rate.
  - Repo: `judge_alignment` in `analysis/helpers/tools.py` ("Pass as the positive class");
    judges store `label_convention: "pass_positive"`.
- **The exception:** the TA study groups (Antaripa, 4 and 6 Nov) use **positive = Fail**: there
  "TPR" = failures caught. Swap TPR ↔ TNR when you read those notes. Her "TPR first" (4 Nov) =
  the reader's TNR. Checked from the notes only, not the recordings.
- **Common data-science convention:** the class you want to detect (disease, fraud, failure) is
  positive. So outside sources usually match the study groups, not the reader. Neither is wrong;
  always check which class is positive first.
- **HW7** switches to 1 = failure: "failure sensitivity" = HW5 TNR; "pass specificity" = HW5 TPR.
- My v1 test result: TPR 0.60 (8 of 20 good replies flagged), TNR 0.85 (3 of 20 failures missed).

### Q: Why does the HW5 judge run through DocETL? Do we need it? (2026-12-18, asked during HW6)
- **What DocETL is:** a large system for LLM pipelines over many documents (operators `map`,
  `filter`, `reduce`, `resolve`, `split`/`gather`, joins; an optimizer; the DocWrangler UI).
- **What HW5 uses:** only the `map` operator, through the Python API
  (`analysis/helpers/scale.py`, `_run_docetl_map`). For each trace it fills the frozen judge
  prompt + a fixed ending ("write a critique, then return Pass or Fail"), calls the model via
  LiteLLM, and returns the declared fields `{critique, result}`.
- **What DocETL does not do:** it does not make the traces (the agent does), and it does not
  compute TPR/TNR. Course code parses `result` (a string: pass/passed → Pass, anything else →
  Fail), turns it into 1/0, and compares it with the human labels (`_tpr_tnr` in
  `analysis/helpers/reporting.py`).
- **We do not need DocETL.** One LiteLLM call with structured output (a JSON schema for
  `critique` and `result`) gives the same result. The course likely uses DocETL because it runs
  one prompt over hundreds of traces with no loop code, and because the tool probably comes from
  an instructor's research group (not confirmed).
- **The one rule:** measure TPR/TNR with **the same wrapper** (prompt ending, output fields,
  parser) that you use later. Choose a wrapper at the start → no extra work. Change it after
  measuring → rerun it on the same human labels and use the new TPR/TNR.
- Example: HW6 Harbor tests use the same DocETL `map` wrapper (`harbor_adapter/export.py`), so the
  HW5 TPR 0.947 applies there. A script that asks for "PASS/FAIL" with no critique is a
  different judge and must be measured again.

## Checklist (handout deliverables; paths are under analysis/state_hw5/ for state files)

- [x] Walkthrough of the HW5 materials (read only; the student's answers to the 4 check questions are pending)
- [x] Reference viewer built (notes/hw5/reference_viewer.html)
- [x] Student reads the reading set (stopped at 31 by Q141; code check of F3/F5/F6 on all 100 instead)
- [x] Extract Part A Pass/Fail rules from the student's reasons
- [x] Skills: write-judge-prompt, validate-evaluator read from GitHub (not installed locally)
- [x] Part A: failure definition for `uninformative_response` (question, Pass/Fail rules, evidence)
- [x] Labels: `hw5_labels/uninformative_response.jsonl` (1 = Pass, 0 = Fail); final 47 Pass / 53 Fail
- [x] Part B: `analysis/run_judges.py` `prepare_inputs()` -> `hw5_trace_inputs.json` (no labels or notes in the input)
- [x] Part B: `split_data()` 20/40/40, seed 7 -> `splits.json`; check class counts
- [x] Part C: `analysis/prompts/uninformative_response-v0.txt` (training examples only)
- [x] Part C: dev run (paid: show model + trace count, wait for approval) -> `analysis/report/dev-<judge_id>.json`
- [x] Part C: judge verdict + critique beside the human label in the review app; inspect every disagreement
- [x] Part C: revisions v1 and v2 (2, within the handout limit; Q156 third not used); stopped by Q171 (v2 worse, v1 best)
- [x] Part D: freeze, test run (paid, approval) -> `analysis/report/test-<judge_id>.json`; no test predictions before freeze
- [x] Part D: decision: student would not use the gpt-4o-mini judge (TPR 0.60: 40% false alarms)
- [x] Part E: commit all artifacts; keep HW4 files (state under analysis/state_hw5, Q130; disclose)
- [ ] Video: student's choice
