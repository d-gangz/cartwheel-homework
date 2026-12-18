# Metrics by stage: corrected prevalence vs pass@k / pass^k

A concept guide for one question: the course uses two kinds of agent metrics. What does each
measure, and at which stage of the evaluation cycle do you use it?

## 1. The short answer

You choose the metric by **the question you ask**:

- "How often does **failure mode X** happen across many different inputs?" → **corrected
  prevalence**.
- "How reliably does the agent handle **this specific task**?" → **pass@k / pass^k**.

They measure different things, so neither one replaces the other.

## 2. The core difference: what one data point is

| | Corrected prevalence | pass@k / pass^k |
|---|---|---|
| One data point | **Many different inputs, each run once** | **One fixed input, run n times** |
| Question | How often does a failure mode happen? | How reliably does this agent version succeed on this task? |
| Grouped by | Failure mode | Task (eval case) |
| Judge error | Corrected with TPR/TNR (Rogan-Gladen + bootstrap) | Not corrected; use code checks or a frozen, high-TPR judge |
| Example | "About 12% of replies have an unsupported policy claim" | "e-001 passed 1 of 5 runs: pass@1 0.2, pass^5 0" |

- **pass@k needs repetition.** A production trace is a different input, run once, so n, c and
  k do not exist for it.
- **Prevalence needs variety.** It describes a population of inputs, not one task.
- **A link:** pass@1 = c/n (reader 3.2). Prevalence is like a one-run success rate across many
  different tasks.

## 3. The two pass metrics

With n runs and c passes (reader 3.2; HW6 Part B):

| Metric | Question | Formula | Use for |
|---|---|---|---|
| pass@k | Does at least one of k runs pass? | 1 − C(n−c, k) / C(n, k) | Capability: can the agent do it at all? |
| pass^k | Do all k runs pass? | C(c, k) / C(n, k) | Reliability: must work every time (refunds, permissions) |

- pass@k goes **up** as k grows; pass^k goes **down**.
- **n** = runs you observe (a budget choice). **k** = the question size (a product choice;
  default k = 1). k ≤ n.

## 4. The stage map

| Stage | Homework | Data | Metric used to track it | Why |
|---|---|---|---|---|
| 1. Error analysis | HW4 | Traces a human reads | Counts per failure mode | Find **what** fails |
| 2. Measure | HW5 | Many unlabeled traces, once each | Judge TPR/TNR → **corrected prevalence** | Know **how often** each mode happens |
| 3. Build the test set | HW6 Part A | Cases from failures, n = 5 | Pass rate → regression or capability | Fix a set of the **same** inputs |
| 4. Improve | HW8/HW9 | Dev cases (and optionally a fixed input set) | See section 5 | Prove that **a change** helped |
| 5. CI gate | HW6 Parts C/D | All cases, n = 5 per PR | Regression: any failed run blocks. Capability: report pass@k | Stop a change that **breaks** something |
| 6. Monitor | HW7 | A sample of production traces | Judges → **corrected failure rate over time**, plus latency, cost, tool calls | See **drift** and new failures |
| 7. Back to 1 | | A flagged trace, checked by a human | | It becomes a new case |

## 5. The Improve stage uses both

| Step in Improve | Metric | Source |
|---|---|---|
| Choose what to fix | **Prevalence** | HW8: choose the highest-prevalence failure from the HW5 report that a dev case scores |
| Decide whether a change helped | **Dev-case pass metrics** (mean case score, `write_pass_5`, cost), **or** corrected prevalence on the same fixed inputs | HW8; reader Module 5, Table 5.3 |
| Confirm after deploy | **Prevalence** through monitoring | Reader 3.4 |

**Corrected prevalence before/after a change is valid** if you:
1. rerun the agent on **the same inputs** (for example the HW3 scenarios), not on new traffic;
2. check that the judge's TPR/TNR still hold on the new agent's replies (reader 3.4.2);
3. compare the **confidence intervals**, not only the point estimates;
4. accept the cost: for example, 500 inputs = 500 agent runs + 500 judge calls per change.

| | Prevalence on a fixed input set | Dev cases with pass metrics |
|---|---|---|
| Inputs | Many (hundreds), each run once | Few (about 10), each run n times |
| Shows | The effect across a failure mode | The effect on specific tasks, including reliability |
| Cost per change | High | Low (HW8 budget: 150 runs) |

## 6. How many runs: n = 5 vs n = 50

| | n = 5 | n = 50 (or 10 to 100) |
|---|---|---|
| Job | **Decide**: the CI gate on every PR | **Measure**: a precise rate for one task |
| Why | Enough to separate 5/5 from unreliable, and cheap | A tight rate; too expensive for every PR |
| Source | Reader 3.2 (standard for CI) | Shreya, Lecture 6 notes (n = 50, k = 1 or 5); reader 3.2 (10 to 100 trials outside CI) |
| In HW6 | Baselines and CI runs | Part E's 15 runs is a small version |

Example: e-011 gave 3/5 and then 1/5 in two n = 5 jobs. That spread is normal for n = 5.

## 7. Where the sources disagree

1. **Can a capability case block CI?** Reader: yes, if its rate drops below the baseline.
   **HW6 handout: no.** For the homework, the handout wins.
2. **Runs per regression case in CI.** One reader sentence says once; elsewhere the reader and
   the handout say 5 trials. The homework uses 5.
3. **LLM judges in CI.** TA study group (20 Nov): use only deterministic checks in CI. Reader and
   handout: frozen judges with measured TPR/TNR are allowed. Higher rank: reader and handout. Both
   support the practice of preferring code checks for blocking.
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

## Sources and limits

- Course reader: Module 2 (2.9, 2.22), Module 3 (3.1.4, 3.2, 3.3, 3.4), Module 5 (5.1.1,
  Table 5.3). Summarized; nothing quoted at length.
- Course notes: Lecture 5 (topics 13, 15), Lecture 6 (topics 2 to 4, 9, 10), office hours
  1 Nov, TA study group 20 Nov.
- Handouts: `homework/module-3/hw6.md`, `homework/module-5/hw8.md`.
- Not from the course: "corrected prevalence on a fixed input set to decide keep or revert"
  (section 5) is our own reasoning. The course's HW8 method is dev cases. The Discord question
  asks about it.
- The n = 50 statement comes from the student's lecture notes, not the video.
