# Metrics by stage: corrected prevalence vs pass@k / pass^k

A concept guide for one question: the course uses two kinds of agent metrics. What does each
measure, and at which stage of the evaluation cycle do you use it?

**Source tags** (full list at the end):
- `[R §x p.N]` = course reader, section x, PDF page N (`eval-read.pdf`).
- `[L5 t13]` = Lecture 5 notes, topic 13. `[L6 t9]` = Lecture 6 notes, topic 9.
- `[OH 1 Nov]` = office hours notes. `[SG 20 Nov]` = TA study group notes.
- `[HW6 L17]` = `homework/module-3/hw6.md`, line 17. `[HW8 L93]` = `homework/module-5/hw8.md`, line 93.
- `[ours]` = our own reasoning, not stated by the course.

## 1. The short answer

You choose the metric by **the question you ask**:

- "How often does **failure mode X** happen across many different inputs?" → **corrected
  prevalence** `[R §2.9 p.64]` `[R §2.22 p.87]`.
- "How reliably does the agent handle **this specific task**?" → **pass@k / pass^k**
  `[R §3.2 p.93]`.

They measure different things, so neither one replaces the other. Shreya calls them two levels:
judge metrics (TPR/TNR) and agent metrics (pass@k) `[OH 1 Nov]`.

## 2. The core difference: what one data point is

| | Corrected prevalence | pass@k / pass^k |
|---|---|---|
| One data point | **Many different inputs, each run once** `[R §2.9 p.64]` | **One fixed input, run n times** `[R §3.2 p.93]` `[L6 t2]` |
| Question | How often does a failure mode happen? | How reliably does this agent version succeed on this task? |
| Grouped by | Failure mode `[R §2.9 p.64]` | Task (eval case) `[L5 t13]` |
| Judge error | Corrected with TPR/TNR (Rogan-Gladen + bootstrap) `[R §2.22 p.87]` `[R §3.4.1 p.96]` | Not corrected; code checks or a frozen judge with measured TPR/TNR `[R §3.1.5 p.92]` `[HW6 L93]` |
| Example | "About 12% of replies have an unsupported policy claim" | "e-001 passed 1 of 5 runs: pass@1 0.2, pass^5 0" |

- **pass@k needs repetition.** A production trace is a different input, run once, so n, c and
  k do not exist for it `[ours]`.
- **Prevalence needs variety.** It describes a population of inputs, not one task `[ours]`.
- **A link:** pass@1 = c/n `[R §3.2 p.94]`. Prevalence is like a one-run success rate across
  many different tasks `[ours]`.

## 3. The two pass metrics

With n runs and c passes `[R §3.2 p.94]` `[HW6 Part B]`:

| Metric | Question | Formula | Use for |
|---|---|---|---|
| pass@k | Does at least one of k runs pass? | 1 − C(n−c, k) / C(n, k) | Capability: can the agent do it at all? `[L6 t3]` |
| pass^k | Do all k runs pass? | C(c, k) / C(n, k) | Reliability: must work every time (refunds, permissions) `[R §3.2 p.94]` `[L6 t4]` |

- pass@k goes **up** as k grows; pass^k goes **down** `[L6 t4]`.
- **n** = runs you observe (a budget choice). **k** = the question size (a product choice;
  default k = 1) `[L6 t2]` `[L6 t4]`. k ≤ n `[tests/eval/passk.py]`.

## 4. The stage map

The cycle: error analysis → measure → fix → PR → run all tasks → deploy → monitor → back to
error analysis `[L6 t9]` `[R ch.3 intro p.89]`.

| Stage | Homework | Data | Metric used to track it | Why | Source |
|---|---|---|---|---|---|
| 1. Error analysis | HW4 | Traces a human reads | Counts per failure mode | Find **what** fails | `[R §2.22 p.87]` |
| 2. Measure | HW5 | Many unlabeled traces, once each | Judge TPR/TNR → **corrected prevalence** | Know **how often** each mode happens | `[R §2.9 p.64]` `[R §2.22 p.87]` |
| 3. Build the test set | HW6 Part A | Cases from failures, n = 5 | Pass rate → regression or capability | Fix a set of the **same** inputs | `[HW6 L17]` `[HW6 L125]` `[R §3.1.4 p.92]` |
| 4. Improve | HW8/HW9 | Dev cases (and optionally a fixed input set) | See section 5 | Prove that **a change** helped | `[R §5.1.1 p.118]` `[HW8 L120]` |
| 5. CI gate | HW6 Parts C/D | All cases, n = 5 per PR | Regression: any failed run blocks. Capability: report pass@k | Stop a change that **breaks** something | `[HW6 L135]` `[L6 t9]` `[R §3.3 p.95]` |
| 6. Monitor | HW7 | A sample of production traces | Judges → **corrected failure rate over time**, plus latency, cost, tool calls | See **drift** and new failures | `[R §3.4 p.95]` `[R §3.4.1 p.96]` `[R §3.4.3 p.96]` `[SG 20 Nov]` |
| 7. Back to 1 | | A flagged trace, checked by a human | | It becomes a new case | `[R §3.4.4 p.97]` `[L6 t9]` |

## 5. The Improve stage uses both

| Step in Improve | Metric | Source |
|---|---|---|
| Choose what to fix | **Prevalence**: the highest-prevalence failure from the HW5 report that a dev case scores | `[HW8 L93]` |
| Decide whether a change helped | **Dev-case pass metrics** (mean case score, `write_pass_5`, cost) | `[HW8 L120]` `[R §5.1 p.119]` `[R Table 5.3 p.125]` |
| | **or** corrected prevalence on the same fixed inputs | `[ours]` (asked on Discord) |
| Confirm after deploy | **Prevalence** through monitoring | `[R §3.4 p.95]` |

**Corrected prevalence before/after a change is valid** `[ours]` if you:
1. rerun the agent on **the same inputs** (for example the HW3 scenarios), not on new traffic;
2. check that the judge's TPR/TNR still hold on the new agent's replies `[R §3.4.2 p.96]`;
3. compare the **confidence intervals**, not only the point estimates;
4. accept the cost: for example, 500 inputs = 500 agent runs + 500 judge calls per change.

| | Prevalence on a fixed input set | Dev cases with pass metrics |
|---|---|---|
| Inputs | Many (hundreds), each run once | Few (about 10), each run n times |
| Shows | The effect across a failure mode | The effect on specific tasks, including reliability |
| Cost per change | High | Low (HW8 budget: 150 runs `[HW8]`) |

Related course practice: HW7 compares failure rates across two periods `[SG 20 Nov]`; Glean runs
offline evals, then A/B tests `[Guest Glean]`.

## 6. How many runs: n = 5 vs n = 50

| | n = 5 | n = 50 (or 10 to 100) |
|---|---|---|
| Job | **Decide**: the CI gate on every PR | **Measure**: a precise rate for one task |
| Why | Enough to separate 5/5 from unreliable, and cheap | A tight rate; too expensive for every PR |
| Source | `[R §3.2 p.93]` (standard for CI) | Shreya: n = 50, k = 1 or 5 `[L6 t5, ~16:22]`; 10 to 100 trials outside CI `[R §3.2 p.93]` `[R §3.2.1 p.94]` |
| In HW6 | Baselines and CI runs `[HW6 L22]` | Part E's 15 runs is a small version `[HW6 L22]` |

Example: e-011 gave 3/5 and then 1/5 in two n = 5 jobs. That spread is normal for n = 5
(`notes/hw6/hw6-progress.md`).

## 7. Where the sources disagree

1. **Can a capability case block CI?** Reader: yes, if its rate drops below the baseline
   `[R §3.1.4 p.92]` `[R §3.3 p.95]`. **HW6 handout: no** `[HW6 L135]`. For the homework, the
   handout wins.
2. **Runs per regression case in CI.** One reader sentence says once `[R §3.3 p.95]`; elsewhere
   the reader `[R §3.2 p.93]` and the handout `[HW6 L22]` say 5 trials. The homework uses 5.
3. **LLM judges in CI.** TA: use only deterministic checks in CI `[SG 20 Nov]`. Reader and
   handout: frozen judges with measured TPR/TNR are allowed `[R §3.1.5 p.92]` `[HW6 L93]`.
   Higher rank: reader and handout. Both support preferring code checks for blocking.
4. **n = 5 vs n = 50.** Not a conflict: n = 5 decides, n = 50 measures (section 6).

## Open question

I asked this on the course Discord (2026-12-18):
- Link: https://discord.com/channels/1368666390185246770/1383192025435869236/1583472872024965264
- The three questions:
  1. Is "pass@k for specific tasks, corrected prevalence for general performance across many
     inputs" the right way to think about the difference?
  2. Is corrected prevalence only for the measure phase, and pass@k / pass^k only for CI? Or can
     each be used in other phases (improve, monitoring), and why?
  3. Are there cases where we should use both for the same decision (for example, whether a
     prompt change helped)?
- Answer: pending. When it comes, record it here and compare it with sections 4 and 5.

## Sources

| Tag | Where |
|---|---|
| `R` | Course reader `eval-read.pdf` (local, not in the repo). Section numbers are stable; page numbers are PDF pages. Summarized, not quoted. |
| `L5`, `L6` | Course notes vault, `007-ai-evals-oct-2026/week-5/5. CI CD for agents.md` and `week-6/6. CI CD continued and retrieval.md` (topic numbers from their topic lists) |
| `OH 1 Nov` | `week-4/Office hours - 1 Nov.md` (two levels of metrics) |
| `SG 20 Nov` | `week-7/Homework study group - 20 Nov.md` (no LLM judges in CI; HW7 compares two periods) |
| `Guest Glean` | `week-5/Guest - How to Optimize Retrieval With Evals ... (Glean).md` |
| `HW6`, `HW8` | `homework/module-3/hw6.md`, `homework/module-5/hw8.md` (line numbers as of 2026-12-18) |

**Limits:**
- `[ours]` marks our own reasoning. The main one is "use corrected prevalence on a fixed input
  set to decide keep or revert"; the course's HW8 method is dev cases. The Discord question
  asks about it.
- Lecture statements come from the student's notes, not from the videos.
- Line numbers in the handouts can move if the course updates them.
