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

## Learning Q&A

## Checklist (handout deliverables; paths are under analysis/state_hw5/ for state files)

- [ ] Walkthrough of the HW5 materials (read only)
- [ ] Install skills: write-judge-prompt, validate-evaluator
- [ ] Part A: failure definition for `uninformative_response` (question, Pass/Fail rules, evidence)
- [ ] Labels: `hw5_labels/uninformative_response.jsonl` (1 = Pass, 0 = Fail)
- [ ] Part B: `analysis/run_judges.py` `prepare_inputs()` -> `hw5_trace_inputs.json` (no labels or notes in the input)
- [ ] Part B: `split_data()` 20/40/40, seed 7 -> `splits.json`; check class counts
- [ ] Part C: `analysis/prompts/uninformative_response-v0.txt` (training examples only)
- [ ] Part C: dev run (paid: show model + trace count, wait for approval) -> `analysis/report/dev-<judge_id>.json`
- [ ] Part C: judge verdict + critique beside the human label in the review app; inspect every disagreement
- [ ] Part C: at most two revisions; explain why we stopped
- [ ] Part D: freeze, test run (paid, approval) -> `analysis/report/test-<judge_id>.json`; no test predictions before freeze
- [ ] Part D: decision: would the student use the judge (student's call)
- [ ] Part E: commit all artifacts; keep HW4 files
- [ ] Video: student's choice
