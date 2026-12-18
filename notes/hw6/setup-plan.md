# HW6 setup plan (shared understanding, 2026-12-18)

Agreed with the student before any HW6 work. Details and Q&A: [../hw6-progress.md](../hw6-progress.md).

## Goal

Turn HW4 failures into automatic tests that run on every pull request. Regression cases block a
bad change; capability cases report progress.

## 1. Models and keys

- Agent: `gpt-4o-mini` (`OPENAI_API_KEY`), the same for the baseline, CI and Part E.
- Judge (mode 3 only): course reference judge `unsupported_policy_claim-v3`, `claude-opus-4-6`
  (`ANTHROPIC_API_KEY`).
- Both keys are set in `.env` (checked 2026-12-18 without showing values). Docker is running.
  Harbor is not installed yet.

## 2. Reference bundle

- Apply `homework/module-3/hw5-reference.patch` (real patch fetched with git-lfs).
- It only **adds 2 new files**: `analysis/prompts/unsupported_policy_claim-v3.txt` and
  `analysis/report/test-unsupported_policy_claim-v3.json`. No existing file changes; HW4/HW5 work
  stays the same.
- The frozen judge record `analysis/state/judges/unsupported_policy_claim-v3.json` is already in the repo.

## 3. Failure modes and cases: 15 cases, 5 + 5 + 5, kept separate

| Mode | Source traces | Graded by |
|---|---|---|
| `allowed_action_not_taken` | 5 of the 15 HW4 traces (e.g. support-0038, 0002, 0220) | Code checks (`refund_status`, `tool_called`) |
| `deciding_policy_not_checked` | 5 of the 11 HW4 traces (e.g. support-0088, 0135, 0133) | Code checks (`tool_called get_policy`, `reply_contains`) |
| `unsupported_policy_claim` | 5 other policy-related traces (different situations from mode 2) | Reference judge only |

- From each old trace, take **only the setup**: user role + ID, the message(s), the facts the
  case assumes. Do **not** reuse the old agent replies or tool calls; the agent runs **new**.
- Confirm that the facts still hold in a fresh database (`world: "reseed"`).
- Choose traces whose correct behavior is clear and checkable.
- The student chooses the traces and approves each case; the agent drafts them.
- Why separate: if one case had both mode 2 and mode 3 graders, a run would pass only if both
  pass, so the failure rate goes up and a failure does not show which mode caused it.

## 4. Baseline (Part A)

- Each case runs 5 times in Harbor, in fresh Docker containers.
- 5/5 pass = **regression**; any failure = **capability** (+ `baseline_pass_rate`).
- The results decide; never change a type. Need at least one of each (add cases if not).

## 5. Later parts

- B: implement `pass_at_k`, `pass_hat_k`, `case_passes` in `tests/eval/passk.py` + 3 focused tests.
- C: `.github/workflows/evals.yml`; turn the `evals` workflow on again; handle the known failing
  course test (`test_m2_failure_report_matches_artifact_l_schema`).
- D: intentional regression run + revert run from the same PR; `ci-runs.json`.
- E: one capability case × 15 runs; `eval_results/<case-id>-15.json`.

## 6. Cost

- About 240 agent runs (gpt-4o-mini) and 75–90 `claude-opus-4-6` judge calls in total.
- Before each paid run: show the model, tasks, runs and judge calls, and wait for approval.

## 7. Rules

- Never print or commit keys. Do not commit `.harbor/tasks` or job folders.
- Classifications and the video are the student's.
- Judge verdicts in HW6 are used as they are (no TPR/TNR correction).

## First actions after the green light (free, no paid runs)

1. Apply the reference bundle; confirm only the 2 new files appear.
2. Install `harbor==0.23.0`.
3. Show the candidate source traces for each mode, so the student can choose.
