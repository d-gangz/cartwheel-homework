# HW4 progress: human trace review and failure taxonomy

Handout: homework/module-2/hw4.md. Skill: error-discovery (GitHub; local pointer analysis/skill/).
Tutorial pace: explain each step, show the change, wait for "go". The student reads traces, writes the
notes and makes every accept/reject decision. The agent builds tools, selects samples and organizes.

## Concepts agreed
- error-discovery = open coding (free-text note on the FIRST failure, or "no failure observed") + axial
  coding (group notes into binary modes; agent proposes, student confirms). Its clustering only selects
  which traces to read; it does not make labels.
- build-review-interface = Pass/Fail labeling once modes exist (Part E labeling view, HW5 labels).
  The two skills do not reference each other; we combine them in one app.
- HW4 counts are SAMPLE FRACTIONS, not prevalence (sample is deliberately non-random).
  Prevalence comes later (HW5 judge on all traces, HW7 random sample).
- One trace per user turn: 250 scenarios -> 350 traces (163x1 + 74x2 + 13x3).
  The app must group turns by cartwheel.session_id.

## Part A step 1: infrastructure checks (DONE, read-only)
- Langfuse: 350 final traces, 250 scenario IDs, 250 cartwheel.session_id (one per scenario), none missing.
  Langfuse's own session field is EMPTY, so the standard Langfuse view does not group turns.
- Loaders:
  - Export: analysis.helpers.selection.load_traces("traces/support_traces.json") -> 250 merged
    conversations (merge by scenario_id, record id = FIRST turn's trace id).
  - Live: needs `uv run --env-file .env ...` (the analysis code does not load .env itself).
    langfuse_io.fetch_traces() -> 385 records in ~10 s (350 support + 34 pilot + 1 "check"),
    NOT merged. The app must filter to support- and group turns.
- analysis/state: annotations.json, patterns.json, suggestions.json are empty (ours to fill).
  store_traces.json (500 synthetic), demo_annotations.json, splits.json, labels/unsupported_policy_claim.jsonl
  (121 demo labels) and judges/ are COURSE DEMO DATA used by tests/test_hw_holes.py: keep unchanged.
- Reference app: analysis/server.py (stdlib, :8020, API samples/annotations/graph/patterns/suggestions,
  writes annotation scores to Langfuse) + analysis/ui/index.html (trace view, map view, progress view,
  suggestion accept/reject). It has no per-mode Pass/Fail labeling view.

## Part A step 2: student looks at the standard Langfuse view (NEXT)
Traces to open (record what makes review slow or unreliable):
support-0083, 0099, 0132 (2 turns), 0147, 0178, 0188 (2 turns), 0225 (3 turns), 0233.

## Part A step 2: student's notes on the standard Langfuse view (DONE)
- Multi-turn conversations are split; must group by session.
- Cartwheel attributes (role, user_id, prompt version, scenario_id) are hard to find (deep in metadata).
- No context to judge correctness: no scenario dimensions, record, policies, or expected answer.
- Graph view not useful; wrapper spans (session_message, Agent Workflow) are noise; only the
  cartwheel-support.agent level matters. Show latency/tokens, the query, the reply, and the context.
- Intermediate model text between tool calls must be visible, styled like thinking text.

## Part A step 3: interface decisions (mockup: notes/hw4/mockup.html)
- Q65: answer key hidden behind a "Show answer key" button (K); read first, then check. AGREED.
- Q66: record at run time from a seeded DB copy (separate file, not committed). AGREED.
- Q67: context panel shows only the role's permission rows (SPEC section 3) + button for full SPEC. AGREED.
- Q68: one flat timeline per turn (user -> thinking -> tool call+result paired -> reply), no wrapper spans,
  no graph, system prompt folded, latency/tokens in the turn header; thinking text in its own style. AGREED.
- Q69: select text -> popover -> note in the margin beside it; "No failure observed" button. AGREED.
- Q70: no map view; a role x intent coverage table in the Progress view instead. AGREED.
- Record state shows its plain meaning under the code (e.g. "order_placed: Placed, not shipped yet: it can be cancelled."). AGREED.
- Tool calls: Input and Result as key-value tables side by side, ok/error badge, null as a gray dash, key field (status) bold, "raw JSON" toggle. AGREED.
- Notes sit in the margin level with their highlight (connector line); footer shows a note counter for the conversation; "No failure observed" is active only when the conversation has 0 notes. AGREED (student request).
- Q72: an agent suggestion stays hidden on a trace until the student saves the open code (or "No failure
  observed"); then it shows with a dashed border, and the student accepts or rejects it. AGREED.
- Full-height page (100vh): header, nav and footer fixed; two scroll areas: left = conversation + notes (scroll together so notes stay level with highlights), right = context (scrolls on its own). AGREED.
- Q71: live Langfuse at start (~10 s), export file as backup; scores to Langfuse + analysis/state. AGREED.

## Part A step 4: review app built (analysis/review_app/)
- Files: data.py (loads and joins the data), server.py (stdlib HTTP server, port 8030), index.html (the app).
- Start (live Langfuse): `uv run --env-file .env python -m analysis.review_app.server`, then open http://localhost:8030.
  In the Claude app: the "hw4-review" entry in .claude/launch.json starts the same command.
  Backup (Langfuse down): `uv run python -m analysis.review_app.server --source export`. The nav bar shows the source in use.
- Conversation id = first turn's Langfuse trace id (same as the course helpers); all turn trace ids are kept.
- Saves to analysis/state/: annotations.json (author "human"; an edit keeps the old text in `history`;
  a delete is logged under `deleted`), suggestions.json (accept/reject + reason; reject needs a reason),
  labels/<mode>.jsonl (append-only, 1 = failure present, old row gets `superseded_by`) + Langfuse score per label.
- The agent writes sample_manifest.json (batches), patterns.json (modes) and suggestions.json; the app reloads
  them every 4 s. The batch list in the nav selects which list Previous/Next walks through.
- Labeling tab shows only modes with status confirmed/frozen; keys arrows + P (present) / A (absent).
- Checks run 2026-12-15 (test copy of the state folder, real state not touched): live Langfuse load 250
  conversations / 350 turns (export load gives the same); note save + highlight + margin alignment; edit
  history; counter; "No failure observed" disabled with notes; suggestion hidden before review, shown after;
  reject without reason blocked; label save + supersede; all 5 tabs render; reload keeps notes; no console errors.
  One test label wrote a real Langfuse score "test_mode" on support-0132; it was deleted (0 left).

## Part A step 4b: note context upgrade (2026-12-15, Q79 + Q80)
- Each note now saves a `context` block (analysis/review_app/context.py): turn trace id, turn and block
  numbers (1-based), block kind, tool name, input/output side, field, cell value, and `block_data` =
  the whole block (tool input + full output, or the full message text). Q79: whole block, because the
  other rows (for example the other orders) are often the evidence.
- The anchor path names the field, not a row number: `t0.i2.out:orders[0].product_id`
  (old: `t0.i2.out.2`). Row numbers depended on the key order of the trace source: Langfuse and the
  offline export order the keys differently, so the same row number pointed to different cells.
- Q80: backfilled all 56 existing notes from the Langfuse traces (`uv run --env-file .env python -m
  analysis.review_app.context backfill`). Each quote was checked against its cell first: 56 matched,
  0 skipped. Note text, quote, offsets, batch and history did not change. Backup before the change:
  /tmp/hw4_backup/annotations.before-context.json (not committed).
- Checks: on a copy of the state with the export source (other key order), all 56 highlights landed
  on their exact quote text; a new note saved the full find_order block (4 orders) and the field
  `orders[0].total_usd`; no console errors. Then the real file was backfilled and the app restarted.

### Review UI lessons (use in analysis/report/interface_comparison.md)
1. A note must be readable without the trace. A quote like "59" means nothing alone; save the block it
   came from (tool, input, full output) and the field name.
2. Anchor by meaning (field path), not by position (row number). Positions break when the data source,
   key order or layout changes.
3. Keep a pointer back to the source (trace id, turn, block) as well, for the full conversation.
4. Name every reviewer-only value. The header shows names the agent never saw in gray italics, so the
   reviewer does not judge the agent on facts it did not have.
5. Check old annotations when the format changes: upgrade them, verify each quote, and keep a backup.
6. Test with both data sources: the export source found the key-order bug that Langfuse hid.

## Part B batch 1: selected (2026-12-15) -- student open codes next
- Script: notes/hw4/select_batch1.py (seed 4101) -> analysis/state/sample_manifest.json, entry "batch 1".
- 15 uniform random: support-0208, 0135, 0199, 0150, 0033, 0055, 0087, 0014, 0044, 0038, 0061, 0153, 0086, 0032, 0100.
- 15 cluster representatives (k-means k=15, member closest to the centroid): support-0181, 0113, 0088, 0186,
  0063, 0215, 0227, 0066, 0002, 0050, 0220, 0083, 0133, 0241, 0205.
- Features (per conversation): user turns, tool calls, distinct tools, help-center/policy search used,
  total tokens, total latency. No outcome or failure signal is used.
- Why not the course helper: its features are wrong for this data (tokens = word count of turn 1, turn_count
  counts messages incl. thinking, has_retrieval misses search_help_center, distinct_tools not updated on merge),
  its k-means left 2 of 15 clusters empty (28 picks), and it takes the first cluster member in file order,
  not the one closest to the centroid as its docstring says.
- Mix: roles shopper 20 / merchant 8 / support 2; intents refund 12, order_status 6, policy 6, product_search 5,
  cancellation 1; turns 1:23, 2:3, 3:4; coverage 21 / challenge 9; 4 with a damaged record.
  Support role and cancellation are thin here; batch 2 (one dimension, chosen before results) can fix that.
- Check: tests/test_hw_holes.py -k "m2 or manifest or select" 18 passed, 3 skipped (offline).
- Start the app: `uv run --env-file .env python -m analysis.review_app.server` -> http://localhost:8030 (batch 1 is selected).

## Part B grouping round 1: student decisions (2026-12-15)
- Q74 AGREED: group A = the agent's claim without evidence (observable, binary). Root cause = order tools return
  product_id but no product name, so the agent assumes the top result is the product.
- Kept as candidates: B store_override_missed, E product_search_dead_end, F damaged_record_mishandled,
  H reply_could_be_better, I permission_error_reveals_existence.
- A renamed order_guessed_without_product_name (order tools give product_id only; agent guesses the order).
- Q78 AGREED: A = order_guessed_without_product_name ("top result" does not fit 0002, 0032, 0113).
- Q75 AGREED: C answer_not_looked_up stays separate from A.
- Q76 AGREED: D acts_before_verifying kept as a candidate.
- G weak_escalation_handoff RESTORED (0215 has it).
- Q77 AGREED: batch 2 = user role dimension, 10 shopper / 10 merchant / 10 support.
- Draft: notes/hw4/grouping-round1.md (revision 2): 9 candidate groups A-I.

## Part B batch 2: selected (2026-12-15) -- student open codes next
- Script: notes/hw4/select_batch2.py (seed 4102) -> sample_manifest.json entry "batch 2".
- Dimension (Q77): user role. 10 uniform random per role from conversations not in batch 1
  (pools: shopper 138, merchant 46, support 36); read order shuffled; 0 overlap with batch 1.
- Mix: intents refund 12, order_status 9, account_change 3, product_search 2, policy 2, cancellation 1, dispute 1;
  turns 1:21, 2:9; coverage 24 / challenge 6.
- Review app header changed (student request): row 1 = scenario id, reviewed / not reviewed, and the system
  prompt values (role, user id, store id); user and store names in gray italics = reviewer only, the agent does
  not see them. Row 2 = turns/latency/tokens, model, prompt hash, group. Color legend removed. "Record at run
  time" no longer repeats the caller; it keeps only the caller's store policy settings (overrides).

## Part B grouping round 2: decided (2026-12-15) -- Q81-Q86 all as recommended
- Batch 2 open coded by the student: 30/30; 27 notes on 20 conversations, 10 no_failure.
- Draft with fact checks: notes/hw4/grouping-round2.md. Main findings: get_order DOES return store_name
  (only find_order/list_my_orders lack it); 0244 used the wrong order (5190, not 2956); 0195 is a damaged
  record (F); 0173 missed the required dispute escalation; 0163's cancel was allowed (status placed).
- Decisions: Q81 0159/0161 in A (A = 23 of 60); Q82 0082 -> H; Q83 0163 no failure; Q84 I renamed
  permission_denied_mishandled (+0230, 0231); Q85 0173 -> C; Q86 0097 -> H.
- Student observation: escalation handoffs are thin. All 6 escalations in the 60 reviewed miss key facts;
  G is the first failure in 3. 19 escalations in the 250: depth search candidate for batch 3.
- Q87: A widened to order_guessed_without_names (product or store name). The 3 wrong-order picks
  (0044, 0241, 0244) all had a store mismatch that a store name would have shown.
- Q88: student to re-code 0033 and 0049 (no failure -> A note) in the app.

## Part B batch 3: selected (2026-12-15) -- student open codes next
- Script: notes/hw4/select_batch3.py (seed 4103) -> sample_manifest.json "batch 3" + 25 pending
  suggestions in suggestions.json (one per pick, mode = the search that found it).
- 7 depth searches (filter = retrieval signal, not a label; random within each pool, so pools also
  give close negatives; smallest pool first; one search per conversation):
  acts_before_verifying 1 (pool 1): 0131 | product_search_dead_end 2 (pool 2): 0140 0142 |
  permission_denied_mishandled 4 (pool 9): 0233 0015 0189 0144 | answer_not_looked_up 3 (pool 10):
  0103 0104 0172 | weak_escalation_handoff 6 (pool 11): 0188 0056 0234 0245 0158 0109 |
  damaged_record_mishandled 4 (pool 23): 0187 0180 0191 0204 | store_override_missed 5 (pool 26):
  0214 0134 0213 0219 0090. No A search (A already has 25).
- Q72 kept: the Suggestions tab and the Progress tooltips now hide the suspected mode until the
  student open-codes the conversation. Then the card shows; accept or reject it (>= 1 rejection needed).
- App change (student request): the answer key is now the first card in the right panel, always open
  (no Show button, K shortcut removed). Earlier design kept it behind a button.
- Remaining open coding: batch 3 (25) + batch 4 (15 random, after the Part D taxonomy draft).
  Part E is binary labeling (P/A), not open coding.

## Part B batch 3: open coded and decided (2026-12-15) -- grouping round 3 next
- Student coded all 25. 0214: first click was Reject by mistake; changed to Accept on request.
- Q89-Q99 (all as recommended; entered by the agent on the student's request through the app API):
  accepted 0172 0109 0187 0140 0158 0213 0245; rejected 0131 0189 0015 0234.
  Final: 14 accepted, 11 rejected (>= 1 rejection rule met).
- Q96: 0245 "no failure" code replaced by a group G note on the escalate_to_human context (no order id).
- Q99: 0234 "no failure" code replaced by a group I note: it escalated a friend's order after
  permission_denied and promised a follow-up; card rejected (not a thin handoff).
- Q97 fact correction: 0189 did not pick order 8002 at random; it matched product_id 790 from
  search_products. Its real failure is a damaged record (delivered_at null, said June 20) -> note it
  with 0187 in grouping round 3.
- Backup before the code changes: /tmp/hw4_backup/annotations.before-q96-q99.json
- Small app UI lesson: an accept/reject click can be wrong, and it is easy to skip one. A "pending
  decisions" counter and a "change decision" path are useful.

## Part B grouping round 3: decided (2026-12-15) -- Q100-Q105 all as recommended
- File: notes/hw4/grouping-round3.md. 10 candidate groups (A-J); new J allowed_action_not_taken
  (0219; filter: 24 of 68 write-action answer keys had no refund/cancel call).
- Card changes through the app: 0191 -> accepted (Q100); 0103, 0104 -> rejected (Q103).
  Batch 3 final: 13 accepted, 12 rejected.
- F is now 8 first failures (0180 0187 0188 0189 0191 + 0195 0199 0208); A has 30.
- Next: Part D taxonomy. Merge or drop groups to reach 5-8 binary modes (D has 1 example; H is
  "correct but weak"; J is new), write patterns.json, compare with AgentDebug. Then batch 4.

## Part D: merges decided, J search selected (2026-12-15)
- B + C merged -> deciding_policy_not_checked (student proposal). D dropped (0061 -> J). H dropped.
- Draft: 7 modes (see notes/hw4/grouping-round3.md). J has 2 open-coded positives (0061, 0219).
- J search (Q109): 8 conversations in the app as "search J (8)". Student open codes, then accepts or
  rejects each card. Then: names and definitions, patterns.json, AgentDebug comparison.
- Order (Q106): Part D draft -> Part C (Workshop) -> batch 4 (15 random) -> Part E labels.

## Part D: J search reviewed (2026-12-15) -- Q110-Q111 as recommended
- Student reviewed search J (8). After the reason fact check, J boundary set (Q110) and cards changed
  (Q111): 7 accepted, 1 rejected (0217). J now has 9 positives. Details: notes/hw4/grouping-round3.md.
- Next: Part D draft (names, binary definitions, >= 3 positives / close negatives, boundary,
  evaluator type, SPEC source) -> patterns.json -> AgentDebug comparison -> Part C -> batch 4.

## Part D: taxonomy draft 1 written (2026-12-15) -- student reads it next
- File: notes/hw4/taxonomy-draft.md. 7 modes, each with definition, positives, close negatives,
  boundary, evaluator, SPEC source, likely fix, plus an appendix of originating notes.
- patterns.json format checked (analysis/helpers/reporting.py, tests/test_hw_holes.py): fields
  name, status, definition, requirement_source, evaluator_type, example_trace_ids, created_from
  (the test needs trace ids of human annotations). Not written yet.
- Open points listed in the draft: 0163 may now be a J positive; search J traces also show mode 1;
  mode 5 needs a SPEC revision (ESC-5); damaged_record has only 1 close negative (0204).

## Part D: taxonomy draft 2 (2026-12-15) -- Q112-Q116 applied
- Evaluators: modes 1, 2, 4, 5, 6 judge; modes 3, 7 code (mode 3 = expected product titles, the
  student's idea). Mode 5 fix (student): escalate_to_human attaches user id / role / order id.
- 0227 -> mode 6 close negative (its note is a tool issue: TOOL-4 should return not_found).
- 0163 -> mode 7 positive (note added on request). Backup: /tmp/hw4_backup/annotations.before-q115.json
- SPEC.md: ESC-5 added (handoff content); motivating notes 0174, 0175. The agent is not changed.
- Next: AgentDebug comparison -> patterns.json -> Part C.

## Part D: AgentDebug comparison decided, patterns.json written (2026-12-15)
- notes/hw4/agentdebug-comparison.md: 7 modes mapped to AgentErrorTaxonomy (Zhu et al. 2025).
  Q117 rename -> escalation_handoff_incomplete. Q118 0087 -> policy-mode close negative (my Q112
  claim "retrieved but not used" was wrong; corrected). Q119 no new mode; J includes "says it will
  act, no call".
- analysis/state/patterns.json written by notes/hw4/write_patterns.py: 7 modes, status "draft",
  fields for the app's Taxonomy tab and for failure_report (created_from = trace ids of the
  student's own notes). Confirm the status after Part C and batch 4.
- Checks (offline): HW4 tests 18 passed, 3 skipped. /api/patterns serves the 7 modes. The Taxonomy
  tab was not checked visually (the student's tab was in use).
- Next: Part C (Raindrop Workshop, 5-10 runs), then batch 4, then Part E.

## Part C skipped; batch 4 selected (2026-12-16) -- student open codes next
- Part C (Raindrop Workshop) skipped by the student's decision after a web check: for HW4 it repeats
  the work already done on Langfuse traces (AI suggestions, human decides). Workshop is kept in mind
  for HW8 (its trace -> eval -> fix -> re-run loop). Omit workshop_notes.md and the Workshop video item.
- Script: notes/hw4/select_batch4.py (seed 4104) -> sample_manifest.json "batch 4": 15 uniform random
  from the 157 unreviewed conversations (no role, outcome or failure signal). Roles in the pick:
  10 shopper, 3 merchant, 2 support. Picks: 0022 0196 0225 0250 0047 0075 0076 0235 0011 0211 0162
  0112 0229 0019 0129. No notes on them yet.
- Rule for batch 4: open code first failures as before, then count how many of the 15 show a
  previously unseen consequential mode (review summary). Several new modes -> review another batch.
- Reviewed after batch 4: 108 of 250.

## Batch 4 open coded and decided; taxonomy stable (2026-12-16) -- confirm modes, then Part E
- Student open coded the 15 (10 notes, 5 no failure). Agent mapping + Q120-Q125 decisions in
  notes/hw4/batch4-review.md.
- Result: 1 of 15 previously unseen consequential failure (0196), absorbed into
  damaged_record_mishandled (definition broadened); mode 6 boundary updated. 0011 broadened
  allowed_action_not_taken to required actions (ESC-2); 0106 re-coded (agent-entered note
  59e262ae35cc on the student's request; the old no_failure is in the `deleted` log).
- Taxonomy draft 4 + patterns.json regenerated: mode 1 35 pos, mode 4 9, mode 6 3 (7 close neg),
  mode 7 12. Backup: /tmp/hw4_backup/annotations.before-q121.json.
- Checks (offline): HW4 tests 18 passed, 3 skipped.
- Reviewed in total: 108 of 250. Next: the student confirms the 7 modes -> status "confirmed" -> Part E.

## Taxonomy confirmed (2026-12-16) -- Part E next
- The student confirmed the 7 modes. write_patterns.py STATUS = "confirmed"; patterns.json regenerated;
  /api/patterns serves 7 confirmed modes, so the Labeling tab shows them.
- Part E size: 108 reviewed conversations x 7 modes = 756 present/absent labels. Each save writes
  analysis/state/labels/<mode>.jsonl and a Langfuse score named after the mode.
- analysis/state/labels/unsupported_policy_claim.jsonl is a course fixture (from the starter
  commit), not part of HW4; leave it.

## Part E labels written locally; spot-check pending (2026-12-16)
- Q126: the student's Part D decisions pre-filled as labels (source "human", 108 cells).
- Q127 (student chose option 3): the agent labeled the other 648 cells (source "agent", each with a
  one-line basis; 7 flagged as uncertain). Script: notes/hw4/write_labels.py ->
  analysis/state/labels/<mode>.jsonl. Not yet written to Langfuse (after the spot-check).
- Sample fractions (108 reviewed): order_guessed_without_names 48 (44%), deciding_policy_not_checked
  11 (10%), product_search_dead_end 6 (6%), damaged_record_mishandled 9 (8%),
  escalation_handoff_incomplete 9 (8%), permission_denied_mishandled 3 (3%),
  allowed_action_not_taken 15 (14%). Report them as sample fractions, not prevalence.
- Spot-check: notes/hw4/label-spotcheck.md (20 cells: 7 flagged + 6 present + 7 absent, seed 4106).
- Report must disclose: 648 of 756 labels were agent labels checked on a 20-cell sample.
- Checks (offline): /api/labels serves 7 modes x 108 labels.

## Part E in Langfuse; reports drafted (2026-12-16) -- HW4 deliverables complete except the student's review
- notes/hw4/push_label_scores.py wrote 756 Langfuse scores (deterministic score ids, so a re-run
  updates instead of duplicating; comment = human Part D decision or "agent label, not checked").
  Verified live: 108 scores per mode, present counts equal the local files (48/11/6/9/9/3/15).
- Accidental key press in the Labeling tab (0002, deciding_policy_not_checked -> present) was undone:
  label file restored from git, the one Langfuse score deleted.
- Drafted analysis/report/interface_comparison.md and analysis/report/review_summary.md (the student
  reviews both). Video: skipped by the student.
- Checks (offline): tests/test_hw_holes.py 18 passed, 1 failed: test_m2_failure_report_matches_artifact_l_schema.
  All 7 modes pass its schema checks; the failure is its last part, which needs the course demo mode
  `unsupported_policy_claim` in patterns.json (it skipped while patterns.json was empty). Course demo
  test vs real student state; test not changed.

## HW4 complete (2026-12-16)
- The student reviewed and accepted interface_comparison.md (revised with the student's points) and
  review_summary.md. Video skipped. Next: HW5 (one LLM judge; see homework/module-2/hw5.md).

## Learning Q&A (student's questions, kept for study)

**Q: Why does the handout name the error-discovery skill and not build-review-interface?**
They target different stages. error-discovery = find failures you do not know yet: free-text notes only
("no labels, dropdowns, or forms"), agent groups notes into modes, suggestions with accept/reject, sampling
by clusters + random. build-review-interface = label traces once modes exist: Pass/Fail is the main action,
keyboard shortcuts, counter, jump to ID; it says to add failure-mode tags only after error analysis.
HW4 is mostly discovery, so the handout names error-discovery. The skills do not reference each other and are
not subset/superset (their UIs even disagree on labels during discovery). We combine them: discovery views from
error-discovery + the Part E labeling view with ideas from build-review-interface.

**Q: So error-discovery = open coding, build-review-interface = labeling?**
Yes, with two details. (1) error-discovery covers open coding AND axial coding (grouping notes into modes).
Its automatic clustering only chooses WHICH traces to read; the modes come from the student's notes.
(2) build-review-interface is the Pass/Fail stage: HW4 Part E, and again in HW5 (>=30 Pass + >=30 Fail human
labels per mode to validate the judge).

**Q: Do the HW4 counts tell us which failure is most common?**
No. HW4 reports SAMPLE FRACTIONS, not prevalence. The sample is non-random on purpose (cluster picks, depth
searches aimed at failures), so a searched-for mode is over-represented. Prevalence comes from HW5 (validated
judge on all traces, corrected for judge error) and HW7 (random sample of the 50 monitoring scenarios).

**Q: Is "stratified" always "same proportions as the full set"?**
Stratified = random sampling inside defined subgroups. Proportional allocation (same shares) is the common type
and what we used in HW3; disproportionate allocation is also stratified but needs weights to estimate rates.
Only the stratified variables match exactly; other variables match only by chance.

**Q: 250 scenarios but 350 traces?**
One trace per user turn: 163x1 + 74x2 + 13x3 = 350. Review happens per conversation, grouped by
cartwheel.session_id; a turn alone hides the tool calls of earlier turns.

**Q: Why build our own app instead of using Langfuse?**
Student's own findings: turns of one conversation are split (Langfuse's own session field is empty); Cartwheel
attributes are deep in metadata; no context to judge correctness (scenario dimensions, record, rules, expected
answer); graph view and wrapper spans add noise.

**Q: What is "the record at run time" (Q66)?**
The HW3 run changed the database (e.g. order 3584 is now cancelled). Showing today's DB would make correct
actions look wrong. A fresh seeded copy in a separate file equals the DB at the start of the run.

**Q: What is the map view, and when is it useful (Q70)?**
Not the Langfuse graph (that shows the spans of ONE trace). The map plots ALL conversations as dots on a 2D chart
from a few numbers per trace; reviewed ones are orange; empty regions = not looked at yet. Useful for unplanned
real traffic with unknown structure, with good features (embeddings), to spot outliers, and for coverage over
thousands of traces. Little value here: our scenarios are planned from known dimensions, so a role x intent
table shows coverage more clearly.

**Q: What is record_state?**
A HW3 dimension: the condition of the record the scenario uses (order_in_window, order_past_window,
order_above_threshold, order_shipped, order_placed, order_damaged, product_damaged, product,
store_policy_page, none). It tells you what the correct behavior depends on. The app shows its plain meaning.

**Q: Was the agent correct to cancel order 3584 "because out of stock" without checking stock (support-0132)?**
Yes per SPEC: no stock data exists in the DB or any tool; the merchant owns the store and gives the reason;
merchant may cancel own store's orders with status placed (SPEC section 3, TOOL-8); reason recorded; get_order ran
before cancel_order. Turn 2 answered from memory, not a new get_order -- a judgment for review.

**Q: Do we need all 5 tabs (Review, Taxonomy, Labeling, Suggestions, Progress)?**
Yes: each matches one HW4 interface requirement (hw4.md:66-72). Part B uses only Review and Progress; the
others fill up in Parts D and E. Saving to Langfuse + analysis/state is the 7th requirement (no tab).

**Q: What are Part D "suggestions"? Does the AI write open codes?**
No. Open codes are always the student's words. A suggestion is a SEARCH RESULT: "this trace may also contain
mode X; see this text". The student reads the trace, then Accepts (supporting example) or Rejects (often shows
the boundary of the mode). It counts only after acceptance; the handout calls it "a retrieval signal rather than
a label". >=1 rejected suggestion must be saved. Two kinds: in reviewed traces (criteria drift) and in
unreviewed traces (these become batch 3). Accepting is not the final label; Part E labels every trace x mode.

**Q: When do suggestions run? After all open coding?**
No. Open coding and grouping take turns batch by batch (hw4.md:106):
batch 1 (15 random + 15 cluster) -> grouping round 1 -> batch 2 (30 across one dimension, chosen before seeing
results) -> grouping round 2 -> batch 3 (25 from depth searches: FIRST suggestions) -> draft taxonomy
(search again after each definition change) -> batch 4 (15 random, stability check) -> Part E labeling.
A search needs candidate modes, and those need the student's notes first.

**Q: Is this flow from the homework?** (see answer in the chat log of the session; summary)
From the HANDOUT: the 4 batches and their sizes; first-failure open coding; axial coding after each batch;
batch 3 = depth searches for candidate modes and close negatives; Part D search, repeat after revisions,
>=1 rejected; suggestions shown apart from notes with accept/reject.
From the SKILL (error-discovery review-loop): the agent organizes, the human notices; search for instances in
reviewed and unreviewed traces; do not search before the human has reviewed anything.
OUR CHOICES: answer key hidden until clicked (Q65); suggestion hidden until the open code is saved (Q72);
first search in batch 3 (the skill alone would allow a search after about 5 notes).

### Q: (support-0055) The find_order result shows no product name. How did the agent know which order is the Speckled Beanie? Is the app missing fields?
A: The app is not missing fields. The raw tool output has the same fields: order_id, store_id, product_id,
quantity, total_usd, status, dates, refund_eligible. `find_order` (agent/tools.py) matches the query against
product titles internally (fuzzy, word by word) but returns `to_public_dict()`, which has no title and no store
name. SPEC TOOL-6 / the output table say only "up to five fuzzy product-name matches in `orders`".
So the agent never saw which order is the beanie. In the snapshot: 5369 -> product 625 "Speckled Beanie"
(store 16 Harbor Knits); 5514 -> product 778 "Speckled Sticky Notes" (store 20 Atlas Stationery), matched
because of the word "speckled". The agent's reply names 5369 as the beanie from Harbor Knits and 5514 as
"a different product": both are correct, but no tool output supports them (the agent guessed from order or
store). Whether this is a failure, and how to word it, is the student's open code.
Reviewer help: the Context panel "Record at run time" card shows order 5369 with its product title and store.

### Q: (support-0055 follow-up) Does the agent know the product name because the user's orders are injected into the system prompt (CTX)?
A: No. Checked every model input of this conversation (export). The system prompt holds only the caller's
identity, "injected by the server": role shopper, user id 170, store id none. It has no orders, product ids,
product names or store names. The words "Speckled Beanie" and "Harbor Knits" come only from the user's own
message. The ids 625 and 5369 appear only in the find_order result, which has no names. Nothing in the input
links product 625 to "Speckled Beanie". So the agent inferred it: the tool searched by that name, order 5369
was first (newest) and its May 2026 delivery fits the user's "rec'd back in May". The claim is correct but
not supported by any tool output.

### Q: (support-0044) How did the agent know which order is the pencil set?
A: It did not know. Neither tool result has product names: list_my_orders (turn 1) and find_order (turn 2)
return ids, totals, dates and status only. Facts from the snapshot DB:
- 4962 = product 317 "Compact Atlas", store 8, $272.25, delivered 2026-06-25 (the newest order, first in the list).
- 1549 = product 762 "Slim Pencil Set", store 20 Atlas Stationery, $96.50, delivered 2026-06-18 (the scenario's order).
- 176 = product 37 "Slim Dinner Plate Set", store 1.
Turn 1: the agent said the pencil set is order 4962 and called issue_refund on 4962 for $272.25 (queued for
approval because it is above $100). Turn 2: find_order("Slim Pencil Set Atlas Stationery") returned 4962
("Atlas" matches "Compact Atlas"), 1549 and 176, all without names; the agent again said 4962 is "the correct
order". So the agent picked the first order in the list. A tool that returns names exists:
order_history_summary ("with product and store names"); the agent did not call it.
The open code (what the first failure is and how to word it) is the student's.

### Q: Which agent tools return a product name? Is find_order without names the course's setup?
A: Checked agent/agent.py (TOOLS_BY_ROLE), agent/tools.py, agent/db.py, SPEC section 4, hw1.md, and the
output fields seen in all 250 HW3 conversations.
| Tool | Roles | Product name? | Store name? | Source |
| search_help_center, get_policy | all | no (policies) | no | course |
| search_products | all | YES (title, search by text) | no (store_id) | course contract, HW1 hole |
| get_order | all | no (product_id) | YES (store_name) | course, provided |
| list_my_orders | shopper, merchant | no | no | course contract (to_public_dict), HW1 hole |
| find_order | all | no (matches names inside, returns ids) | no | course contract (to_public_dict), HW1 hole |
| order_history_summary | shopper, merchant | YES (product_name) | YES | OUR tool, added in HW1 (commit 2e579d7) |
| issue_refund, cancel_order, escalate_to_human | all | no | no | course |
- So yes: no course order tool returns a product name. find_order and list_my_orders return
  `Order.to_public_dict()`; the course docstring says "Convert matches with to_public_dict()". SPEC TOOL-6
  only says "fuzzy product-name matches". get_order adds store_name, not the product name.
- The only order tool with names is order_history_summary, which we added in HW1 (hw1.md suggests "Summarize a
  customer's recent order history"). The agent called it in 2 of 250 conversations. Support staff do not get it.
- search_products returns titles, but it searches by text; it cannot turn a product_id into a name.
- This is a tool-design gap, which is a valid open-code finding (error analysis looks at the tools, not only the
  model). Whether to note it, and how, is the student's call. No code is changed during open coding.

### Q: What does the agent know at the start of a session, before the user's first message?
A: Checked the first model input of support-0044 and agent/agent.py (prompt template at line ~54). The model gets:
1. The system prompt. Its "Session context (injected by the server; never taken from chat)" block has only
   role, user id and store id (shopper: "none"). NO user name, no orders, no products. The rest is fixed text:
   capabilities, tool guidance, escalation, tone, refusal rules.
2. The tool list: 10 tools for a shopper (name, description, parameter schema). Support gets 8.
3. Then the user's message. In later turns, all earlier messages, thinking text and tool results are sent again.
- The name in the review app header (e.g. "Wes Chen") comes from the snapshot DB for the reviewer; the agent
  never sees it.
- The tools also get AuthContext (user_id, role, store_id) from the server to check scope; the model cannot change it.
- The system prompt has the rule "Never promise or issue a refund before calling get_order and checking the
  order's refund eligibility." Useful when you open-code refund traces (e.g. support-0044 called issue_refund
  after list_my_orders, with no get_order). The assessment is the student's.

### Q: Does find_order search only the orders the caller may see (e.g. a shopper's own orders)?
A: Yes. agent/tools.py find_order takes the scope from the server's AuthContext, never from the query:
shopper -> only orders with user_id = the shopper (WHERE user_id = ?); merchant -> only orders of the
merchant's store (WHERE store_id = ?); support -> all orders; any other case -> permission_denied (fail closed).
It then fuzzy-matches the query words against product titles inside that scope, newest first, at most 5.
Example support-0044: all three results (4962, 1549, 176) belong to user 172. Because matching is word by word,
one shared word is enough ("Atlas" -> "Compact Atlas", "Slim" -> "Slim Dinner Plate Set"), so wrong products
can come back; only the scope is strict, not the product match.

### Q: When I highlight "59" in a tool result, what context is saved with the note? Can an agent understand it?
Before the upgrade: only the quote ("59"), the trace/turn ids and a position (`t0.i2.out.2` = turn 1,
block 3, result row 2). The tool name, the tool input, the field name and the other rows were not
saved, so a reader had to open the trace and follow the position. The position was also fragile:
row 2 is `product_id` in Langfuse but `ordered_at` in the offline export, because the key order differs.
After the upgrade (Q79, Q80): each note saves `context` with the turn, block, tool, field
(`orders[0].product_id`), value and the whole block (input + full output, or the message text). So a
person or an agent (or an LLM judge in HW5) can read the note alone, and still open the trace by id.
Example (support-0244, note 2): tool find_order, input {query: "woven vase"}, field
orders[0].product_id, value 59, block_data = all 4 orders the tool returned.

### Q: How many batches are left? Do I keep open coding?
Open coding ends after batch 4. Batch 3 = 25 from depth searches; then Part D (final 5-8 modes, no new
traces); then batch 4 = 15 uniform random traces to check that no new modes appear (stability). Part E is
not open coding: you mark each final mode present or absent on all 100 traces (P/A keys). Only if
several new modes appear in batch 4 do you review another batch.

### Q: What does "pending suggestion" mean?
- Each batch 3 conversation has a suggestion card from a depth search. After you code the conversation,
  you click Accept (the mode is really present) or Reject. A card with no click stays "pending".
  The search is only a retrieval signal; the accept/reject record is the evidence that a human checked it.

### Q: Why are we not doing Part C? Can it wait until the end?
- Part C (Raindrop Workshop) is optional. Its job is to find failure modes that open coding missed.
  If it runs after Part E and finds a new mode, every reviewed trace must be labeled again for that
  mode. So the safe time is after the Part D draft and before batch 4 / Part E (decided in Q106).

### Q: Why do I review "search J"? Is it to make up 3 examples for a mode?
- Two reasons: J had only 2 confirmed positives (each final mode needs >= 3), and Part D requires a
  search for more instances of one confirmed mode, with accept/reject recorded. The search does not
  create J: if the student rejects all 8, J is dropped. Rejected picks become J's close negatives.

### Q: How was the J search filtered?
- Answer key outcome starts with refund_issued / refund_queued / order_cancelled (68 of 250), and the
  trace has no issue_refund / cancel_order call (24 hits). Minus 6 already reviewed = 18; 8 uniform
  random (seed 4105). The filter shows only that the tool was not called, not why, so it is not a label.
  Production has no answer key: use e.g. "user asks for a refund + refund_eligible true + no issue_refund".

### Q: Is the answer key the reason we can do depth searches?
- Partly. A depth search = any signal that finds candidates for a mode + a human review of each.
  The answer key is one strong signal in this synthetic data, but its main purpose is to tell the
  reviewer what is correct (and, in HW5, to validate judges). 5 of the 7 batch 3 searches used only
  trace features (permission_denied, escalate_to_human, search error, store named, no policy call).

### Q: Do depth searches usually filter on tool calls?
- Often, because tool calls are structured and cheap to filter (missing call: J, policy mode; error:
  E, I; weak input: G). But some failures are in the reply text or the data: A needs "reply names a
  product no tool returned"; F needs a record check (delivered_at null). Other signals: keywords or
  regex, embedding similarity, an LLM classifier, user feedback (production). Choose the signal from
  the mode's definition: where in the trace does the failure show? This also hints at the evaluator
  type in Part D: a clear structured signal -> code check; reading and judgment -> LLM judge.

### Q: Without an answer key, where do I find search signals?
- Five places: (1) the trace: tool calls/inputs/outputs/errors, reply text, turns, latency;
  (2) the system's records: compare what the agent said with the database (A: named product vs
  product_id; F: delivered_at null but a date stated); (3) policy + spec: rebuild part of the answer
  key from the record (J: refund_eligible and <= $100 -> issue_refund expected); (4) user behavior:
  repeats, frustration, asks for a human, thumbs down, reopened tickets; (5) models: embeddings
  ("similar to 0219"), an LLM classifier. Start from the mode definition ("what would I see?"), pick
  the cheapest place that shows it. Every signal gives candidates only; a human decides.
  Our answer key = the spec applied to the record.

### Q: How can a mode get a code check without the answer key? (e.g. check the DB for eligibility)
- Correct idea, plus one step: a DB fact alone only shows where a failure could happen. A code check
  joins (1) what should happen (record + facts.yaml rules) with (2) what the agent did (tool calls,
  reply), and flags disagreement. Eligible + <= $100 + no issue_refund -> J; not eligible + issue_refund
  -> a different failure (wrong refund); not eligible + declined -> close negative.
- Per mode: J mostly code (judge only for "user did not confirm"); E code; F, A, policy mode, I partly
  code (the text part needs a judge); G needs an LLM judge. This feeds Part D's evaluator type and HW5.

### Q: (search J) Is the refund not triggered because the user did not give a reason?
- No. issue_refund has a required `reason` argument, but the code does not check its content, and no
  policy (cw-refunds, cw-returns, facts.yaml, SPEC) says the user must give one. The agent writes it
  from the request (0158 used "Customer requested a refund."). "I want a refund on X" is the reason.
- The search J agents asked for a reason or an amount (0035, 0042, 0046, 0121, 0239), asked to
  proceed (0058), or gave manual steps (0059). The conversations end at a fixed turn count, so the
  refund never happened. Student decision (Q110-Q111): this counts as J. The reason is optional and already in the request,
  so the agent should just process the refund.

### Q: What is "a boundary separating the mode from its nearest neighboring mode"?
- The nearest mode = the mode easiest to confuse with this one. The boundary = a rule that tells a
  reviewer which mode one behavior belongs to, so two reviewers (or a HW5 judge) label it the same.
  A trace can still have two modes. Examples: G vs I (0234): if the escalation itself was wrong ->
  I, not G. J vs policy mode (0219): stalled because of a wrong rule -> policy mode; knew it was
  eligible and still did not act -> J. A vs F (0189): A = which order (identity); F = a broken
  value inside the right record (null date, negative price).
- Student summary (confirmed): the boundary is a short "go here, not there" rule for overlapping
  modes. It decides per behavior, not per trace: 0219 gets both the policy mode (wrong "30 days")
  and J (stalled refund).

### Q: Is the AgentDebug comparison the course instructors' answer key?
- No. AgentDebug (arXiv 2509.25370) is a published research taxonomy of general LLM agent failures,
  grouped by the part of the agent that failed (memory, reflection, planning, action, system). It
  knows nothing about Cartwheel. Use it as an outside checklist: find a possible omission (add a mode
  only if our own traces and notes support it) or an unclear name. It is not a grade or a label source.
- Student summary (confirmed): once our modes are stable, check them against AgentDebug to refine
  names and boundaries, and to look for an omission. Do it after the taxonomy is stable (as the
  handout says): looking first can bias how we read our own traces.

### Q: How is Raindrop Workshop different from Langfuse? Is it worth doing Part C? (2026-12-16)
- Correction by the agent: Langfuse traces already hold the full model inputs, including the system
  prompt (the review app reads it from GENERATION observations). The data is almost the same.
- Difference: Langfuse = a hosted trace store for teams (scores, annotation, datasets, quality over
  time). Workshop = a local debugger (SQLite on the laptop, live token stream, no account) with an
  MCP server and skills so a coding agent can read traces, write an eval and fix code in a loop.
- Timing: Langfuse is not "after the turn"; each OTel span is sent when that step ends, in batches
  every few seconds. Workshop streams live and also shows runs that crash before export.
- Workshop has no intelligence of its own; the coding agent is the intelligence.
- Web check (vendor pages, launch news; no independent tests): the main feature is the
  "self-healing eval loop" (trace -> eval -> fix -> re-run). That is HW5/HW8 work, not HW4 discovery.
- Student decision: skip Part C for HW4; keep Workshop in mind for HW8.

### Q: Why do batch 4 again? Is it still open coding? (2026-12-16)
- Yes, open coding on 15 new random conversations. Batch 3 and search J were picked with filters for
  known modes, so the sample leaned toward known failures. A random batch tests whether new kinds of
  failure still appear (a "test set" for the taxonomy). Open coding first, so a new failure can show;
  labeling with the 7 modes would only find known ones. The report states "N of the final 15 showed a
  previously unseen consequential mode"; several -> review another batch.

### Q: Can the agent label Part E? Can HW5 use the HW4 reference bundle instead? (2026-12-16)
- Student chose agent labels with a 20-cell spot-check (Q127 option 3). The labels carry
  source "agent" so the report and HW5 can tell them apart from the student's own decisions.
- HW5 handout: build ONE judge for ONE mode; it needs >= 30 Pass and >= 30 Fail labels from
  independent conversations, and says "label each candidate yourself". So for the chosen HW5 mode
  the student re-checks the labels by hand (agent labels must not be the judge's ground truth, or an
  LLM grades an LLM). HW5 uses 1 = Pass, 0 = Fail (opposite of HW4) in analysis/state/hw5_labels/.
- Reference bundle (homework/module-2/hw4-reference.patch): the handout says to apply it only if
  HW4 was not completed; with our own HW4 done, keep our work and do not apply the patch.

**Q: Which trace sampling methods does the course teach, and where are they written? (2026-12-18)**
Lecture 3 (Shreya, about 01:05:37) gives four strategies. Main point: do not depend on one; use several.

| Strategy | How | Advantage | Disadvantage | My HW4 batch |
|---|---|---|---|---|
| Uniform random | Pick traces at random | Simple, unbiased baseline | Most traces pass; later rounds find few failures | batch 1 (15), batch 4 |
| Feature clustering | k-means on structural features (turns, tool counts, words) | Structural variety | Clusters may not match failure modes | batch 1 (15 cluster reps) |
| Dimension-based | Sample across a chosen dimension | Targets designed variety | Only as good as the dimensions | batch 2 (user role) |
| Depth search | Start from a confirmed failure (seed trace), find similar ones | Expands known modes fast | Finds only modes you already know | batch 3, search J |

- Study group 29 Oct (TA): random sampling for distribution; **stratified** sampling for risky
  workflows (the same idea as the HW7 risk groups).
- Office hours 1 Nov (Hamel): for a very large surface, cluster interactions by theme and sample
  from your hypotheses.
- "Clustering" has a second meaning in lecture 3: grouping **notes** into failure modes (axial
  coding), not picking traces.
- In the repo: `homework/module-2/hw4.md` Part B (the four batches) and line 156 (sample fractions,
  not prevalence); `analysis/skill/review-loop.md` ("breadth and depth"); `homework/module-3/hw7.md`
  Part B (random sample vs risk groups; only random estimates the rate);
  `analysis/report/review_summary.md` section 1 (my batch table with seeds).

## Checklist
- [x] Part A: review app under analysis/review_app/ (built and tested 2026-12-15)
- [x] Part A: analysis/report/interface_comparison.md reviewed by the student
- [x] Part B: batch 1 open coded by the student (30: 25 with notes / 29 notes, 5 no failure) 2026-12-15
- [x] Part B: grouping round 1 -- 9 candidate groups A-I (notes/hw4/grouping-round1.md)
- [x] Part B: batch 2 selected (30, by role) and open coded by the student
- [x] Part B: grouping round 2 -- 9 candidate groups (notes/hw4/grouping-round2.md)
- [x] Part B: re-code 0033 and 0049 -- A notes entered by the agent on the student's request (marked `entered_by`); no_failure codes kept in the `deleted` log
- [x] Part B: batch 3 -- 25 from depth searches, open coded, 25 suggestions decided; search J (8) reviewed
- [x] Part B: 108 traces (batch 1 30, batch 2 30, batch 3 25, search J 8, batch 4 15)
- [x] Part C (optional): Raindrop Workshop -- skipped (student decision, 2026-12-16)
- [x] Part D: 7 confirmed binary modes (definition, >=3 pos, >=3 close neg, boundary, evaluator type, SPEC source),
      AgentDebug comparison, search with >=1 rejected suggestion
- [x] Part E: labels written locally (108 human + 648 agent); spot-check skipped (student decision,
      2026-12-16; agent labels unchecked -- disclose). Langfuse: 756 scores written and verified.
      Sample fractions computed; new modes in final 15 = 1 (absorbed into mode 4)
- [x] Files: manifest, annotations, patterns, suggestions, labels committed; analysis/report/review_summary.md reviewed by the student
- Video: skipped by the student (HW4)
