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
- Full-height page (100vh): header, nav and footer fixed; two scroll areas: left = conversation + notes (scroll together so notes stay level with highlights), right = context (scrolls on its own). AGREED.
- Q71: live Langfuse at start (~10 s), export file as backup; scores to Langfuse + analysis/state. AGREED.

## Checklist
- [ ] Part A: review app under analysis/review_app/ + analysis/report/interface_comparison.md
- [ ] Part B: >=100 traces in 4 batches (15 random + 15 cluster; 30 by one dimension; 25 depth; 15 random)
- [ ] Part C (optional): Raindrop Workshop -- student decides
- [ ] Part D: 5-8 binary modes (definition, >=3 pos, >=3 close neg, boundary, evaluator type, SPEC source),
      AgentDebug comparison, search with >=1 rejected suggestion
- [ ] Part E: every mode x every reviewed trace; Langfuse scores + analysis/state/labels/; sample fractions;
      new modes in final 15
- [ ] Files: sample_manifest.json, annotations.json, patterns.json, suggestions.json, labels, review_summary.md
- Video: student's choice (skipped in HW3)
