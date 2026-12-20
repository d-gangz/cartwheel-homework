# HW7 setup plan

Status: **waiting for the student's green light** (2026-12-20).
Handout: `homework/module-3/hw7.md`. Decisions and reasons: [hw7-progress.md](hw7-progress.md).

## What we want to learn

1. How to measure a failure rate **after** deployment, from a small random sample.
2. Why the random sample and the risk groups have different jobs.
3. How to correct the judge's errors, and how to read a wide interval honestly.
4. What to do when the rate crosses the threshold.

## Settings

| Setting | Choice |
|---|---|
| Judge | `unsupported_policy_claim-v3` (`claude-opus-4-6`), frozen |
| Agent model | `gpt-4o-mini` |
| Random sample | 20% = 10 of 50 conversations |
| Risk groups | `policy_lookup`, `multi_turn` |
| Threshold | 0.15 |
| Period "before" | The HW3 run, 2026-12-14, 12:54:57 to 13:22:04 UTC |
| Period "after" | One new run of the same 50 scenarios |

## Steps

| Part | The agent does | The student does | Paid? |
|---|---|---|---|
| **A** | Runs the 50 scenarios again, checks that all completed, writes `monitoring/config.json` | Approves the run; predicts what will change | **Yes:** 50 conversations (about 71 user messages) |
| **B** | Writes `select_traces` and `monitoring/run.py`; runs the sampling test | Reviews the logic | No |
| **C, code** | Writes the correction and the score records; runs the tests | Reviews the logic | No |
| **C, run** | Runs the monitor for both periods, then `after` a second time; makes the chart | Approves the run; predicts both rates | **Yes:** about 30 judge calls per run, about 90 in total |
| **E** | Formats the README | Writes the four answers | No |

The numbers are estimates. Before each paid step, the agent shows the exact numbers and waits.

## Part D: decide after E

The daily GitHub job and the Langfuse dashboard are mostly setup: our Langfuse runs on the
student's computer, so a GitHub-hosted runner cannot reach it. To learn the idea without that setup,
`monitoring/run.py` will support `--last-hours 24`, and we can run it by hand. This shows how the daily
job works, but it does **not** complete Part D.
