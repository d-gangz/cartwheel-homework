# How an LLM judge gives you a number you can trust

A study note for HW5. Written by the agent for the student, 2026-12-16. Checked and updated 2026-12-17 (section 3.7 added after the test run).

**Two names used in this note:**

- **"The homework"** = the HW5 handout (`homework/module-2/hw5.md`) **plus** the helper code that the course staff put in this repo (`analysis/helpers/`). **We follow the homework.**
- **"The reader"** = the course reader (`eval-read.pdf`), sections 2.11–2.14 and Appendix A.2–A.4. The `validate-evaluator` skill (github.com/ai-evals-course/evals-skills) follows the reader.

The ideas are the same in both. Where the homework is different, this note says so with ⚠️.

**About the numbers:** every number was computed with code. The judge results in the examples of sections 3.1 – 3.6 are **made up**, to show the method. Section 3.7 uses our **real** HW5 test result (frozen v1, gpt-4o-mini).

---

## 1. The big picture

### 1.1 The goal

> **Estimate the agent's true pass rate on traces that nobody labeled, with an honest range.**

You cannot get this directly, because the judge makes errors. So you first measure the judge, then use what you learned to correct the judge's answer. That gives **two questions, in this order**:

| # | Question | The number | Its range | In HW5 |
|---|---|---|---|---|
| **1** | How good is the **judge**? | TPR and TNR | Wilson range | **Required** (Parts C, D) |
| **2** | How good is the **agent**? | θ (theta): the true pass rate | Bootstrap range | Optional |

Question 1 must come first. You cannot correct the judge's errors until you know how big they are.

### 1.2 The steps (memorize this line)

> **Label → Split → Tune on dev → Test once → Use on new traces**

| Set | Size (ours) | Use |
|---|---|---|
| **Train** | 20 (8 Pass, 12 Fail) | Choose examples for the prompt |
| **Dev** | 40 (16 Pass, 24 Fail) | Run each prompt version, read the disagreements, revise |
| **Test** | 40 (16 Pass, 24 Fail) | Run the frozen judge **once**: the honest numbers |

### 1.3 Each step: the tool, and the homework vs. the reader

| Step | Homework tool (what we use) | The reader / skill | Different? |
|---|---|---|---|
| Label | Your 100 labels, `analysis/state_hw5/hw5_labels/uninformative_response.jsonl` | One trusted expert labels 100–200 traces | Same idea |
| Split | `split_labels(...)`, called by `split_data()` in `analysis/run_judges.py`: 20 / 40 / 40, seed 7 | 10–20 / 40–45 / 40–45, ideally 30–50 per class | Our sets are smaller |
| Run on dev | `register_judge(...)`, then `run_judge(judge_id, split="dev")` (sends each trace through DocETL, saves every verdict) | Run the judge on dev | Tool only |
| TPR, TNR | `judge_alignment(judge_id, split="dev")` | Same formulas | Same |
| Range for TPR, TNR | **Wilson**, returned by the same `judge_alignment` | **None** | ⚠️ Homework only (section 3.4) |
| When to stop revising | **At most 2 revisions, no required number** | Until TPR and TNR > 90% (skill: minimum 80%) | ⚠️ Different rule (section 3.5) |
| Test | `freeze_judge(judge_id)`, then `run_judge(..., split="test")` and `judge_alignment(..., split="test")`. The code refuses a test run before freezing. If test is much worse than dev, see section 3.6. | Run once on test | Tool adds a lock |
| Raw rate on new traces | `run_judge(judge_id, split="store")` | Run the judge on new traces | Tool only |
| Correct the rate → θ | `corrected_prevalence(judge_id)`. Reports the **failure** rate (1 − θ). | Same formula. Reports the **pass** rate θ. | Same formula, opposite direction |
| Range for θ | **Bootstrap** in the same `corrected_prevalence`. Redraws the test pairs **and** the new-trace verdicts. | **Bootstrap** that redraws **only** the test pairs | ⚠️ Different method (section 4.5) |

All homework tools are already in the repo (`analysis/helpers/`, written by the course staff). We do not write any of the formulas ourselves. We use them because:

1. They read our saved files (`analysis/state_hw5/`), so no 0/1 lists are copied by hand.
2. They handle the label direction. Our saved labels use 1 = Fail, but the formulas use 1 = Pass. The helpers convert them.
3. They have safety locks: no test run before freezing, and no θ without a frozen, tested judge.

---

## 2. The words

| Word | Meaning | Example |
|---|---|---|
| **Label** | **Your** verdict on one trace. We treat it as the truth. | full-022: Pass |
| **Verdict** (prediction) | **The judge's** verdict on the same trace | Judge: Pass |
| **Pair** | (your label, the judge's verdict) for one trace | (Pass, Pass) |
| **Positive / negative** | In this course, positive = **Pass**, negative = **Fail** | |

**The four kinds of pair (the confusion matrix):**

| | You said **Pass** | You said **Fail** |
|---|---|---|
| Judge says **Pass** | ✅ **TP**: agree | ❌ **FP**: the judge **missed a failure** |
| Judge says **Fail** | ❌ **FN**: a **false alarm** | ✅ **TN**: agree |

---

## 3. Question 1: how good is the judge?

### 3.1 TPR and TNR

```text
TPR = TP / (TP + FN) = Passes the judge also called Pass / all traces you called Pass
TNR = TN / (TN + FP) = Fails the judge also called Fail  / all traces you called Fail
```

**TPR is not "true pass rate".** It is the judge's **hit rate on your Passes**. TPR and TNR describe the **judge**, not the agent.

**Example (made up), on a test set like ours (16 Pass, 24 Fail):**

| | You: Pass (16) | You: Fail (24) |
|---|---|---|
| Judge: Pass | **14** (TP) | 4 (FP) |
| Judge: Fail | 2 (FN) | **20** (TN) |

- TPR = 14 / 16 = **0.875**: the judge recognizes 87.5% of good replies.
- TNR = 20 / 24 = **0.833**: the judge catches 83.3% of bad replies.

**Why two numbers and not one "accuracy":** accuracy here is (14 + 20) / 40 = 85%. But a judge that **always** says Fail gets 60% accuracy, with TNR = 1.0 and TPR = 0. One number hides which kind of error the judge makes. Section 4.2 shows that the two kinds of error push the agent's pass rate in **opposite** directions, so we need both.

**Tool:** `judge_alignment(judge_id, split)` counts TP, FN, FP, TN and returns TPR and TNR.

### 3.2 Why dev and test both give TPR and TNR

- **Dev:** you compare prompt versions here. But you **tuned** the prompt to these 40 cases, so the dev score is a little too good.
- **Test:** the frozen judge never "trained" on these 40 cases. This gives the **honest** TPR and TNR. These are the numbers you report, and the ones question 2 uses.

### 3.3 The Wilson range

#### Why a range

0.875 came from only 16 cases. With another 16 Pass replies, the judge might get 13 right (0.81) or 16 right (1.00), just by chance. So 0.875 is **one noisy estimate** of the judge's real hit rate.

The range answers: **"Which real hit rates are believable, given 14 of 16?"** For 14 of 16, the answer is **0.64 to 0.97**: the judge could really be weak (64%) or excellent (97%).

More cases give a narrower range for the same rate:

| Result | Rate | 95% Wilson range | Width |
|---|---|---|---|
| 14 of 16 | 0.875 | 0.640 – 0.965 | 0.33 |
| 70 of 80 | 0.875 | 0.785 – 0.931 | 0.15 |
| 350 of 400 | 0.875 | 0.839 – 0.904 | 0.07 |

#### What "95%" means

"A 95% Wilson confidence interval" = the Wilson method, set to a 95% confidence level.

- **It is not a target.** It does not mean that TPR or TNR must be 95%.
- **It is a setting.** It decides how wide the range is. In the formula it is the number z = 1.96.
- **What it promises:** if you repeated the whole check many times with new labeled cases, about 95 of every 100 ranges would contain the judge's real hit rate.
- A higher level (for example 99%) gives a wider range. 95% is the usual choice, and the handout asks for it.

#### Two ranges, one formula

| Range | k (number correct) | n (number of cases) | Example |
|---|---|---|---|
| For **TPR** | TP | all traces you labeled Pass | 14 of 16 → 0.640 – 0.965 |
| For **TNR** | TN | all traces you labeled Fail | 20 of 24 → 0.641 – 0.933 |

#### The formula

```text
p̂      = k / n
d      = 1 + z² / n                 (z = 1.96 for 95%)
center = (p̂ + z² / (2n)) / d
half   = (z / d) × √( p̂(1 − p̂) / n  +  z² / (4n²) )

range  = center − half  to  center + half
```

**Worked by hand for 14 of 16:**

| Step | Calculation | Value |
|---|---|---|
| p̂ | 14 / 16 | 0.875 |
| z² | 1.96² | 3.8416 |
| d | 1 + 3.8416 / 16 | 1.2401 |
| center | (0.875 + 3.8416 / 32) / 1.2401 = (0.875 + 0.1200) / 1.2401 | **0.802** |
| inside the root | 0.875 × 0.125 / 16 + 3.8416 / (4 × 256) = 0.00684 + 0.00375 | 0.01059 |
| half | 1.96 / 1.2401 × √0.01059 = 1.5805 × 0.1029 | **0.163** |
| range | 0.802 ± 0.163 | **0.640 – 0.965** |

**In words:**
- `p̂(1 − p̂) / n` is the normal "noise" of a rate from n cases. A bigger n gives less noise.
- The `z²` parts pull the center a little toward 0.5. They keep the range sensible when n is small or the rate is near 0 or 1.

**Tool:** you do not calculate this yourself. `judge_alignment` returns both ranges (`tpr_interval`, `tnr_interval`).

### 3.4 ⚠️ Why the homework adds Wilson when the reader does not

- **The reader** reports TPR and TNR as single numbers. It shows their uncertainty **later**: in question 2, the bootstrap range for θ redraws the test pairs, so the noise in TPR and TNR appears in θ's range. It also asks for 30–50 cases per class, which keeps that noise small.
- **The homework** makes question 2 **optional**, and our test set has only 16 Pass and 24 Fail. If you stop after question 1, nothing would show how uncertain TPR and TNR are. So the handout **requires** Wilson: "calculate a 95% Wilson confidence interval for each rate" (Part C), and report "TPR, TNR, intervals" (Part D).

### 3.5 Using the result: targets, decisions, and fixes

#### ⚠️ The targets: the skill has them, the homework does not

| Source | What it says |
|---|---|
| `validate-evaluator` skill | Target: TPR **and** TNR > 90%. Minimum acceptable: both > 80%. Keep revising until then. |
| TA, HW5 session (6 Nov) | About 90% TPR and 80–85% TNR is good enough (a guide) |
| **Homework** | **No number. At most 2 revisions.** "Explain whether you would use the judge based on the rates **and uncertainty**." |

So in HW5, nobody grades you against 80% or 90%. You **decide** whether you would use the judge, and you justify the decision with the rates **and** their Wilson ranges.

**Why the homework limits revisions:** with only 40 dev cases, many revisions fit the prompt to those 40 cases (overfitting), and the dev score becomes too optimistic.

#### Reading a range against a target

Use the rate to compare with the target, and the range to say how sure you are (example target: 80%):

| Where the range sits | Example | What you can say |
|---|---|---|
| All of it above the target | 0.86 – 1.00 | "Above 80%, and we are sure." |
| It crosses the target | 0.64 – 0.97 | "Probably above 80%, but the sample is too small to be sure." |
| All of it below the target | 0.44 – 0.79 | "Below 80% for sure. Fix the judge." |

**A limit of our sample size.** These are the best results possible with our test set:

| Result | Rate | 95% Wilson range |
|---|---|---|
| 16 of 16 Pass right | 100% | 0.81 – 1.00 |
| 15 of 16 | 94% | 0.72 – 0.99 |
| 24 of 24 Fail right | 100% | 0.86 – 1.00 |
| 22 of 24 | 92% | 0.74 – 0.98 |

Even a **perfect** judge cannot show a range entirely above 90% with 16 Pass cases. With this little data you can show "probably good", not "proven above 90%". That is a limit of the sample, not of the judge. You write it in the report as a limit.

#### Where the range changes a decision

1. **Part C, comparing versions.** v0 has TPR 0.81 (0.57 – 0.93) and v1 has 0.88 (0.64 – 0.97). The ranges overlap almost fully, so the gain may be chance. Keep a revision because the **disagreements** you read show that it fixed a real problem, not only because the number went up.
2. **Part D, the decision.** For example: "TPR 0.88 (0.64 – 0.97), TNR 0.83 (0.64 – 0.93), on 16 Pass and 24 Fail. Both are above the skill's 80% minimum, but the low edges are near 64%. I would use the judge to track trends, and check by hand before important decisions."
3. **Planning more labels.** Only **more labeled cases** make a Wilson range much narrower. A better prompt changes the rate; the width changes only a little.

#### When the numbers are not good

First read **every** disagreement and decide its cause (the handout's three causes):

| Cause | Fix |
|---|---|
| The judge is wrong | Change the prompt (a clearer rule, or a better example from train) |
| **Your label** is wrong | Correct the label (dev only), log it, recompute |
| The rule is unclear | Make the definition clearer, then recheck the labels it affects |

If a rate stays low (the skill's table):

| Problem | Fix |
|---|---|
| TPR and TNR both low | Use a more capable judge model |
| One low, one acceptable | Read the disagreements of the low one only |
| Both stop improving below the target | Split the rule into smaller checks, one judge each |
| Wrong on one type of input (for example staff users) | Add a targeted example from **train** |
| Your labels seem inconsistent | Re-examine the labels; the rule may need work |
| The range is too wide to decide | Label more cases. In HW5 we cannot add more now, so report it as a limit. |

After two revisions, you stop. If the rates are still low, you report them, the likely cause, and what you would do next. That is an accepted result.

### 3.6 When dev is good but test is bad

**Sources.** All paths are relative to the course notes folder `~/gang-personal/supa-brain/raw/courses/eval-course/`. The reader and the handout do not discuss this case.

| Source | File | Where in the file |
|---|---|---|
| Lecture 4 (Shreya, Hamel): overfitting, "be nervous" about a perfect judge | `007-ai-evals-oct-2026/week-4/4. Error Analysis, Measuring with Evaluators.md` | Section 11, "Train, Dev, and Test Splits" |
| Lecture 5 (Shreya): the "stilted or corny" judge; test TNR higher than dev | `007-ai-evals-oct-2026/week-5/5. CI CD for agents.md` | Section 9, "The dev/test gap" |
| HW5 study group, 4 Nov (TA Antaripa): 90–95% on dev, 50–60% on test; restart with new splits; easy test traces | `007-ai-evals-oct-2026/week-5/Homework study group - 4 Nov.md` | Section 6 (overfitting); section 8, "Homework 5 Walkthrough" ("Pitfall: a low test score"); section 11, "Confidence Intervals" |
| HW5 study group, 6 Nov (TA Antaripa): do not improve the prompt from test | `007-ai-evals-oct-2026/week-5/Homework study group - 6 Nov.md` | Section 8, "Freeze the Judge and Run It on the Test Set" |
| Office hours, 8 Nov (Shreya): at least about 50 failures in the test set | `007-ai-evals-oct-2026/week-5/Office hours - 8 Nov.md` | Section 25, "When to Realign Judges, and How Large the Sets Must Be" |
| Office hours, 12 Nov (Hamel, the question from Ed): "about 95%" overfit prompts; look at test only once; "the definition of insanity" | `007-ai-evals-oct-2026/week-6/Office hours - 12 Nov.md` | Section 7, "An LLM Judge That Passes on Dev but Fails on Test" |
| Cohort 006, office hours 1 Oct (Shreya): small splits can still overfit | `006-ai-evals/7-1-oct-oh.md` | The question from Sachin P on prompt optimization |
| Cohort 006, interview prep 2 Oct (Hamel): a dev/test gap is evidence to investigate | `006-ai-evals/2-oct-bonus-evals-interview-prep.md` | Section 5, "Designing experiments and interpreting trade-offs" |
| Homework tools: `freeze_judge` is one-way; a new version locks test again | `analysis/helpers/guards.py` (in this repo) | The module docstring and `check_freeze_allowed` |

#### What it means

The test set is there to find this problem. A good judge gets **about the same** TPR and TNR on dev and on test. A large drop on test is a strong sign of **overfitting**: the prompt learned the details of the 40 dev cases, not the rule.

> "Overfitting is not hill climbing. Hill climbing means just improving on a metric. Overfitting means you improved so much that the improvement doesn't translate to other samples." (Shreya, lecture 4)

Example from the study group: TPR and TNR are 90–95% on dev, and only 50–60% on test.

Hamel's warning: if the judge agrees with you **perfectly** on dev, be nervous. You probably overfit.

#### Why it happens: four causes

Check them in this order. Cause 1 is the most common.

##### Cause 1: the prompt is overfit

- **What it is:** the prompt has rules that fit the dev cases, not the general rule. Hamel: "about 95% of the time, the prompt is obviously overfit."
- **Why it happens:** too many revisions on a small dev set. Each revision adds a detail for one or two disagreements. After many revisions, the prompt "memorizes" dev. This is worse when an AI rewrites the prompt without control.
- **How to see it:** read the prompt.
  - Look for rules or words that fit only one or two dev traces.
  - Look for odd text that an AI added during the revisions. Hamel's example was "an additional amendment".
  - A **perfect** score on dev is also a warning sign (Hamel, lecture 4).
- **How to fix:** two parts. First fix the prompt, then get a fair test for the fixed prompt.

  ⚠️ **The order matters: Part 1 before Part 2.** Hamel (office hours 12 Nov) first recommends a reshuffle, then warns: **do not only reshuffle and repeat.** He called that "the definition of insanity": doing the same thing and expecting a different result.
  - ❌ **Insanity:** the test is bad → reshuffle → tune the same way → the test is bad again → reshuffle again... The prompt keeps the same weakness, so every new split shows the same problem.
  - ✅ **What he recommends:** the test is bad → read the prompt and find the cause → fix it → **then** reshuffle (or use a new test set) and test once.

  **Part 1: fix the prompt.**
  1. Remove the over-specific rules and the odd text.
  2. Keep the prompt short and general.
  3. Plan fewer revisions next time. Study group 4 Nov: about 4–5 at most.

  **Part 2: get a test set that the fixed prompt was not tuned against.**
  You changed the prompt because of a bad test result. So the old test set is no longer a fair check: you would be testing the prompt on the cases that made you change it. Choose **one** of these two ways.

  **Way A: reshuffle (the course's way).** You use **the same labeled traces**. You do **not** label any new traces.
  1. Put all the labeled traces in one pool: the old train, dev **and** test traces together.
  2. Split the pool again at random into new train, dev and test sets (for example 20 / 40 / 40). With the homework tool: run `split_labels` again with a **different seed**. It replaces the old split. Choose the new seed **once**, before you see any result (see "seed shopping", section 4.5).
  3. Choose the prompt examples again, from the **new** train set only.
  4. Register a **new judge version** and tune it on the **new** dev set.
  5. Freeze it, and run it **once** on the **new** test set.
  6. Report the new test result.
  - **Cost:** no new labels; only new judge runs.
  - **Weak point:** about 40% of the old test traces land in the new test set again. You saw their results, so the new test is not fully "unseen". Hamel: looking a few times is "maybe okay".
  - **Sources:** study groups 4 and 6 Nov; Hamel, office hours 12 Nov.

  **Way B: a new test set (stricter).** You **label new traces** for the test set.
  1. Label new traces: from the same source as before, by the same rule, with both Pass and Fail. Label at least as many as the old test set (ideally about 50 failures, office hours 8 Nov).
  2. Move the old test traces into train and dev. They are good labeled data, so do not throw them away.
  3. The new traces become the new test set. Nobody has seen them.
  4. Choose the prompt examples from train, register a **new judge version**, and tune it on dev.
  5. Freeze it, and run it **once** on the new test set.
  6. Report the new test result.
  - **Cost:** new labels (the most expensive part), and new judge runs.
  - **Why it is cleaner:** no trace in the new test set has been seen.
  - **Homework tool:** `split_labels` cannot do this. It always splits **all** labels at random. You would need to write the split by hand.
  - *Our idea, not the course.* No course note says it. It agrees with Shreya's rule (office hours 8 Nov): you can add traces to the sets, but never put one trace in two sets.

  **Which way?** Way A is the course's way and costs no labels. Way B is stricter but costs new labels. In both ways, you change the prompt only from **train and dev**, never from the test results.

##### Cause 2: chance, from small sets

- **What it is:** the judge is fine, but by luck the test cases were harder (or easier) for it than the dev cases.
- **Why it happens:** with only 16 Pass and 24 Fail per set, one or two cases change a rate by 6–12 points. Shreya said a gap with small samples "may not be statistically significant".
- **How to see it:** compare the **Wilson ranges** of dev and test. If they overlap a lot, the gap can be chance.

  | Dev | Test | Ranges overlap? | Reading |
  |---|---|---|---|
  | TPR 15/16 (0.72 – 0.99) | TPR 11/16 (0.44 – 0.86) | Yes, a lot | Could be chance. Still check cause 1. |
  | TPR 16/16 (0.81 – 1.00) | TPR 8/16 (0.28 – 0.72) | No | A real drop. Overfitting is likely. |
  | TNR 23/24 (0.80 – 0.99) | TNR 14/24 (0.39 – 0.76) | No | A real drop. |

- **How to fix:**
  1. Do **not** change the prompt. Nothing is wrong with it.
  2. Add labels, so that the ranges become narrower and dev and test become more alike. Shreya (lecture 5): add labels to dev. Office hours 8 Nov: at least about 50 failures in the test set.
  3. In HW5, report the gap and the ranges as a limit.
- **New test set?** **No.** The prompt does not change, so the old test is still a fair check. Keep it, and add new labels to it.

The gap can also go the other way. In lecture 5, Shreya's judge had a **higher** TNR on test than on dev. That also concerned her, because dev and test should be similar. Her fix was the same: add more labels to dev.

##### Cause 3: dev and test contain different kinds of trace

- **What it is:** the two sets do not have the same mix, so the judge is tested on traces that it was not tuned for.
- **Why it happens:** the split is random by label only, and small sets can get an uneven mix by chance. The study group (4 Nov) also warns about test traces that are too easy (or too hard): they give a misleading score.
- **How to see it:** compare the mix of the two sets, for example by user role or by type of question.
  - *Our data, not the course:* our test has 7 merchant and 6 support traces; dev has only 5 and 1. If the judge is weak on staff users, test shows it and dev does not.
- **How to fix:**
  1. Reshuffle at random, so that each set gets a fair mix.
  2. Add labels for the kind of trace that is rare.
  3. Make sure that the test set has a good variety, because the test result decides whether the judge is used (study group 4 Nov).
  4. *Our idea, not the course:* also balance the roles in the split.
- **Note:** to reshuffle, follow Way A under cause 1. The new labels in step 2 are **extra** labels: split them at random across all three sets. This is not a new test set (Way B).

##### Cause 4: the labels are not consistent

- **What it is:** you labeled the dev traces and the test traces by slightly different rules.
- **Why it happens:** the rule is not clear enough, or it changed while you labeled. The judge then cannot match both sets.
- **How to see it:** read the test disagreements **after** the result is final, and check your labels against the rule.
- **How to fix:**
  1. Make the rule clearer.
  2. Recheck **all** the labels that the rule affects, in every set, by the same rule.
  3. Measure again.
  4. *Our advice, not the course:* log each change, and report the test score before and after, so that nobody thinks you tuned on test.
- **New test set?** **No.** You fix the labels, not the prompt, and you measure the same test set again.

#### What to do

**Do not** change the prompt to fix the mistakes you see on test. Then test is no longer a held-out set, and its score is no longer honest. Study group (6 Nov): you can take patterns from **dev** only; with the test result, "we can't do anything" to tune the prompt.

The steps, in order:

1. **Find the cause.** Check causes 1–4 above. Do not reshuffle before you find and fix the cause (Hamel's "definition of insanity", cause 1).
2. **Apply the fix for that cause.**
3. **If you changed the prompt (cause 1), get a fair test for it:** Way A (reshuffle) or Way B (a new test set), in cause 1.

Hamel on looking at test more than once: the academic rule is **once**. Looking a few times is "maybe okay", but if you look a lot, you are hill climbing on test.

**How the homework tools handle this:**

- `freeze_judge` is **one-way**. You cannot change a frozen version. To change the prompt, you register a **new version** (for example `uninformative_response-v3`), which locks test again until you freeze it.
- The frozen version's test result stays saved. It is the honest score of that version.

#### What this means for HW5

The handout does not ask for a restart. Part D asks you to **report** the test result and **explain whether you would use the judge**. So in HW5 a bad test score is a valid result, if you report it honestly:

- the dev and test numbers side by side, with their Wilson ranges;
- whether the gap is larger than the ranges explain (cause 2);
- the likely cause (1, 3 or 4), from the prompt and the trace mix;
- what you would do next (the fix for that cause, and the steps above).

Whether to restart in HW5 (Way A or Way B) is **your decision**. It costs a new split or new labels, and more judge runs. The course says it is the right fix in real work.

### 3.7 Is the judge good enough? Which rate matters for your use

TPR and TNR do not give one "good or bad" answer. The answer depends on **what you will use the judge for**. This section shows how to read the two rates for a decision, with our real HW5 test result.

#### What each rate tells you (Pass = positive class)

| Rate | The question it answers | A low value costs you |
|---|---|---|
| **TNR** | Of the replies that **really fail**, how many does the judge catch? | **Missed failures:** bad replies get through unseen |
| **TPR** | Of the replies that **are really good**, how many does the judge accept? | **False alarms:** good replies are flagged, and people waste time on checks |

**Trap: "40% of good replies are flagged" is not "40% of the judge's Fails are wrong".** These are two different questions:

- **TPR looks at your labels first.** "Of the 20 good replies, the judge called 8 Fail" → 1 − TPR = 40% false alarms.
- **The other question looks at the judge's verdict first.** "Of the 25 replies that the judge called Fail, 8 were good" → 32% of its Fails are wrong.

The second number **depends on how often the failure really happens** (the failure rate). The same judge gives:

```text
share of judge Fails that are really Pass =
    (1 − failure rate) × (1 − TPR)
  / [ (1 − failure rate) × (1 − TPR) + failure rate × TNR ]
```

| Real failure rate | Share of the judge's Fails that are really good replies |
|---|---|
| 53% (our labels) | about 29% |
| 20% | about 65% |

So **when failures are rare, most of the judge's Fails are false alarms**, even though TPR and TNR did not change. Real traffic usually has fewer failures than a balanced test set, so this effect is often worse in real use.

#### When TNR matters more, and when TPR matters more

**The rule: favor the rate whose mistake costs you more.**

- **A missed failure costs more** (harm to a user, money, privacy, safety) → **TNR matters more.** Accept some false alarms, because a person can check them.
- **A false alarm costs more** (good work gets blocked, or people waste time and stop trusting the judge) → **TPR matters more.** Accept that a few failures get through.

**TNR first (do not miss failures), Cartwheel examples:**

| Judge | Why a miss is expensive |
|---|---|
| "The agent showed another shopper's order" (privacy) | One miss is a data leak. A false alarm only costs a quick check. |
| "The agent approved a refund over $100 without human approval" | One miss costs real money and breaks policy. |
| "The agent gave legal or medical advice" | One miss can harm a user or the company. |

**TPR first (do not flag good replies), Cartwheel examples:**

| Judge | Why a false alarm is expensive |
|---|---|
| A live guardrail that **blocks** a reply before the user sees it | Each false alarm blocks a good answer, so users get worse service. |
| A release check that stops a deploy when the judge finds failures | False alarms stop good releases, and the team learns to ignore the check. |
| A score in an optimization loop (as in HW8) | False alarms "punish" good behavior, so the optimizer changes the agent in the wrong direction. |
| A rare failure (for example 1 in 100) with a small review team | Most flags are false alarms (see the formula above), and the reviewers waste their time. |

**Both equally:**

| Use | Why |
|---|---|
| Estimating the failure rate (θ, section 4) | The correction needs both rates (TPR + TNR − 1). |
| Comparing two agent versions | An error of either kind can hide a real change or invent one. |

**⚠️ Names in other sources.** This course makes **Pass** the positive class. Many teams and papers make **Fail** the positive class. Then "catch failures" (our TNR) is called **recall** or **sensitivity**, and "accept good replies" (our TPR) is called **specificity**. The names change; the rule stays the same.

#### Step 1: name the use

| Use | What goes wrong if the judge is weak | The rate that matters most |
|---|---|---|
| **Find failures** (monitoring, alerts, a review queue) | A missed failure reaches users | **TNR** first. TPR next: too many false alarms make people stop reading the alerts. |
| **Block or gate replies automatically** (no person checks) | Good replies are blocked, users get worse service | **TPR** (few false blocks) **and** TNR (few bad replies get through). Both must be high. |
| **Estimate the failure rate** (θ, section 4) | The rate is biased and its range is wide | **Both equally.** The correction divides by TPR + TNR − 1 (section 4.3). One weak rate makes the estimate unstable. |
| **Compare two agent versions** (did the change help?) | A real change looks like noise, or noise looks like a change | **Both**, and stable: the same judge on both versions. |
| **Save review work** (a person checks only the judge's Fails) | People still must check many good replies | **TPR**: each false alarm is wasted review time. |

#### Step 2: read the worst case, not only the middle

Use the **low end of each Wilson range** (section 3.3). That is the worst value that the data still allows. If the judge is still useful at the low end, you can use it. If not, the middle number alone does not make it safe.

#### Step 3: find the rate that limits the use

For most uses, the **weaker** of the two rates decides. A judge with one good rate and one bad rate is only as useful as the bad rate allows.

#### Step 4: write the decision

Write: the use, the rate that decides, its value and range, and what a person must still do. For example: "For a review queue, TNR matters most. TNR is 0.85 (0.64 – 0.95), so the judge catches most failures. But TPR is 0.60 (0.39 – 0.78), so a person must check every Fail."

#### Our HW5 judge, worked through

Test: `uninformative_response-v1`, gpt-4o-mini, 20 Pass and 20 Fail.

| | Judge: Pass | Judge: Fail |
|---|---:|---:|
| You: Pass (20) | 12 (TP) | 8 (FN, false alarm) |
| You: Fail (20) | 3 (FP, missed failure) | 17 (TN) |

- **TNR 0.85 (0.64 – 0.95):** fair. The judge catches most failures. At the low end it could miss about a third of them.
- **TPR 0.60 (0.39 – 0.78):** weak. 40% of good replies are flagged as Fail, and the range allows anywhere from about 22% to 61%.

| Use | Verdict for this judge |
|---|---|
| Find failures | **Not good enough alone.** It catches most failures, but each Fail must be checked, because about a third of its Fails are good replies (more when failures are rare). |
| Block replies automatically | **No.** It would block 40% of good replies. |
| Estimate the failure rate | **No.** TPR + TNR − 1 = 0.45, and at the low ends of the ranges only about 0.03, so the corrected rate would have a very wide range. |
| Save review work | **No.** The false alarms remove most of the time saved. |

**Which mistake costs more for this mode?** A missed `uninformative_response` failure is a cluttered or indirect reply. It annoys the user, but it causes no harm, no money loss and no privacy leak. So a miss is **cheap**, and the review time that false alarms waste is the larger cost. **For this mode, TPR matters more.**

**Decision: do not use this judge.** TPR is the main reason: the false alarms remove the time saving. TNR is a second concern: its low end shows that the judge can also miss many failures.

**What would change the decision:** a judge with both rates high **at the low end of the range**. The exploratory gpt-6-luna run (same prompt) gave test TPR 0.95 (0.76 – 0.99) and TNR 1.00 (0.84 – 1.00). Those low ends are good enough for a review queue. But we saw it after the test run, so it needs a new version, a dev check and fresh test labels first (`notes/hw5/exploratory_gpt-6-luna_v1.json`).

#### Summary

| Question | Answer |
|---|---|
| Which rate is more important? | It depends on the use. Name the use first. |
| How do I choose between TNR and TPR? | Favor the rate whose mistake costs more: a costly miss → TNR; a costly false alarm → TPR. |
| How do I read a rate for a decision? | Look at the low end of its Wilson range. |
| Which rate decides? | Usually the weaker one. |
| Does the failure rate matter? | Yes. When failures are rare, more of the judge's Fails are false alarms. |

---

## 4. Question 2: how good is the agent? (optional in HW5)

### 4.1 θ and the raw rate

**θ (theta)** = the share of the agent's replies that **you** would label Pass: the agent's **true pass rate**. You cannot measure it directly unless you label every trace yourself.

What you **can** measure: run the frozen judge on m new, unlabeled traces, and count the k it calls Pass.

```text
p_obs = k / m = traces the judge called Pass / all new traces
```

Example: m = 1,000, k = 500, so **p_obs = 0.50**.

**Tool:** `run_judge(judge_id, split="store")`. This is the only step in question 2 that calls the model (one call per new trace).

### 4.2 Why p_obs is wrong

The judge makes two kinds of error, and they push in **opposite** directions:

- It calls some **real Passes** "Fail" (it misses 1 − TPR of them). This pushes p_obs **down**.
- It calls some **real Fails** "Pass" (it lets through 1 − TNR of them). This pushes p_obs **up**.

So the 50% is a **mix** of real Passes that the judge caught and real Fails that it missed.

### 4.3 The correction formula → θ

**Write down what the judge does** if the true rate is θ:

```text
p_obs  =  TPR × θ          +  (1 − TNR) × (1 − θ)
          ↑                    ↑
          real Passes it      real Fails it wrongly
          calls Pass          calls Pass
```

**Solve for θ** (simple algebra). This is the **Rogan-Gladen correction** (reader equation 2.2):

```text
θ = (p_obs + TNR − 1) / (TPR + TNR − 1)
```

It runs the judge's error **backwards**: "which true rate would make this judge show 50%?"

**Inputs:** p_obs (from the new traces), and TPR and TNR (from **test**, question 1).

**Example:**

```text
θ = (0.50 + 0.833 − 1) / (0.875 + 0.833 − 1) = 0.333 / 0.708 = 0.471
       ↑        ↑            ↑      ↑
  1,000 traces  └── 40 test pairs ──┘
```

**Check that it makes sense,** with 1,000 traces and θ = 47.1%:

| | Real Pass: 471 | Real Fail: 529 | Total |
|---|---|---|---|
| Judge calls Pass | 471 × 0.875 = **412** | 529 × (1 − 0.833) = **88** | **500** (= 50%) ✅ |

A judge with these error rates **would** show 50% when the truth is 47%. The correction finds that truth.

**More examples with the same judge:**

| Judge says (p_obs) | 30% | 40% | 50% | 60% | 70% | 85% |
|---|---|---|---|---|---|---|
| Corrected θ | 18.8% | 32.9% | 47.1% | 61.2% | 75.3% | 96.5% |

**When it fails:** if TPR + TNR − 1 is near 0 (for example TPR = TNR = 0.5), the judge is a coin toss and the bottom of the fraction is near 0. The tools then refuse or warn. Results outside 0–1 are clipped to 0–1.

**Tool:** `corrected_prevalence(judge_id)` does this. It reports the **failure** rate, 1 − θ (for the example: 0.529). Section 4.5 explains the direction.

### 4.4 The bootstrap range for θ

#### The problem

θ = 0.471 has two sources, and they are not equally reliable:

| Part | Value | Comes from | How sure? |
|---|---|---|---|
| p_obs | 0.50 | The judge on **1,000** new traces | Quite sure: 1,000 is a lot |
| TPR, TNR | 0.875, 0.833 | Your labels vs. the judge on only **40** test pairs | **Not sure**: 40 is few (section 3.3) |

So the weak part is TPR and TNR. With a **different** 40 test traces, TPR and TNR would come out a bit different, so θ would change **even if the new traces still gave 50%**. You have only **one** test set, so you cannot see how much θ would move.

Wilson cannot help here. Wilson works for **one** count (k of n), and θ is a fraction built from **three** noisy numbers.

#### The idea

Make many "other data sets that we could have had" **from the data we have**, calculate θ on each, and see how much θ moves.

**Two words to keep apart:**

- **A pick** = take **one** item from a pool at random, write it down, and **put it back** (so it can be picked again).
- **A round** = build **one complete new data set** from many picks, and calculate **one θ\***.

**One round (the homework's way), with 40 test pairs and 1,000 new-trace verdicts:**

```text
ONE ROUND
  Test pool (40 pairs):         pick, put back ... 40 picks
                                → a new test set of 40 → count once → TPR*, TNR*
  New-trace pool (1,000):       pick, put back ... 1,000 picks
                                → a new set of 1,000 verdicts → count once → p_obs*
  Formula:  θ* = (p_obs* + TNR* − 1) / (TPR* + TNR* − 1)      → ONE θ*

REPEAT the round 20,000 times               → 20,000 θ* values
SORT them, CUT the lowest 2.5% and the highest 2.5%
The middle 95% that is left                 → θ's 95% range
```

- **Each round picks a full-size set from each pool:** 40 from the 40 pairs, and 1,000 from the 1,000 verdicts. The picked set has some items 2 or 3 times and some not at all, so its mix is a little different each round, as with a real new data set.
- **The 20,000 is the number of rounds, not of picks.** In total: 20,000 × 40 = 800,000 picks from the test pool, and 20,000 × 1,000 = 20,000,000 picks from the new-trace pool.
- **Count once per round.** The 40 picks only **build** the set. TPR\* and TNR\* are counted **once** from that set, not 40 times. The same applies to p_obs\*.
- **Combine first, make the range last.** The three numbers of one round go into the formula **in that round**. Do not make separate ranges for TPR, TNR and p_obs and then combine them: the worst values almost never occur together, so combined ranges would be much too wide. Only θ gets a range, at the end.
- **Sort and cut, do not average.** The bootstrap measures how much θ can **move**. The average of the θ\* values would only be close to θ again.
- **θ itself does not come from the rounds.** θ comes from the formula, **once**, on the **real** data (0.471). The rounds give only the **range** around it.
- **No model calls.** You only re-count results that you already have.

Report both: **θ = 0.47, 95% range 0.29 – 0.66** (the example at our real size, below).

#### The inputs

| # | Input | Where from | Example |
|---|---|---|---|
| 1 | **The test pairs** (your label, the judge's verdict) | The one test run in Part D | 40 pairs, or just their 4 counts: TP 14, FN 2, FP 4, TN 20 |
| 2 | **The judge's verdicts on the new traces** | `run_judge(..., split="store")` | m = 1,000 and k = 500 |

TPR, TNR, p_obs and θ are **calculated from** these. They are not inputs.

The two inputs are different kinds of data. A **test pair** has your label **and** the judge's verdict. A **new-trace verdict** is **one** value only: what the judge said. There is no label, so it is not a pair. For input 2, the number of traces (m) alone is not enough: to redraw the verdicts, the tool must also know how many are Pass (k).

The number "40" alone is **not** enough. The picks come **from your real results**, so two test sets of 40 with different results give very different ranges (see "What narrows the range" below). But you do not need to know which trace is which: the 4 counts rebuild the same 40 pairs.

#### A small example you can check by hand (10 test pairs)

To keep it short, this example does only the **test part** of each round. p_obs stays at 0.50 in every round (the reader's way, section 4.5). The last paragraph shows what the homework's extra redraw changes.

| Pair # | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Your label | Pass | Pass | Pass | Pass | Fail | Fail | Fail | Fail | Fail | Fail |
| Judge | Pass | Pass | Pass | **Fail** | Fail | Fail | Fail | Fail | Fail | **Pass** |
| Agree? | ✅ | ✅ | ✅ | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |

On 1,000 new traces, the judge says 500 Pass, so **p_obs = 0.50**.

**Step 1: the estimate, from the real pairs.**
TPR = 3 / 4 = 0.75. TNR = 5 / 6 = 0.833. θ = (0.50 + 0.833 − 1) / (0.75 + 0.833 − 1) = 0.333 / 0.583 = **0.571**.

**Step 2: one round.** Make 10 picks from the 10 pairs, with replacement, and count once. These are real rounds from the code:

| Round | Pair numbers picked | Pass labels in the round | Fail labels in the round | TPR\* | TNR\* | θ\* |
|---|---|---|---|---|---|---|
| 1 | 9, 1, 2, 3, 2, 9, 9, 6, 1, 1 | 1, 2, 3, 2, 1, 1 → 6, all right | 9, 9, 6, 9 → 4, all right | 6/6 = 1.00 | 4/4 = 1.00 | **0.50** |
| 2 | 4, 5, 7, 5, 3, 2, 7, 8, 1, 2 | 4, 3, 2, 1, 2 → 5, one wrong (#4) | 5, 7, 5, 7, 8 → 5, all right | 4/5 = 0.80 | 5/5 = 1.00 | **0.625** |
| 3 | 5, 4, 9, 6, 5, 5, 7, 6, 2, 8 | 4, 2 → 2, one wrong (#4) | 5, 9, 6, 5, 5, 7, 6, 8 → 8, all right | 1/2 = 0.50 | 8/8 = 1.00 | **1.00** |
| 4 | 8, 10, 8, 3, 4, 7, 7, 7, 9, 3 | 3, 4, 3 → 3, one wrong (#4) | 8, 10, 8, 7, 7, 7, 9 → 7, one wrong (#10) | 2/3 = 0.67 | 6/7 = 0.857 | **0.68** |

How to read round 2: pair #4 (a Pass that the judge called Fail) was picked once, and pair #10 (a Fail that the judge called Pass) was not picked. So in this round the judge looks perfect on Fails and a little weak on Passes. θ\* = (0.50 + 1.00 − 1) / (0.80 + 1.00 − 1) = 0.50 / 0.80 = 0.625.

**Step 3: repeat** step 2 many times (usually 20,000). Each round gives one θ\*.

**Step 4: the range.** Sort all the θ\* values. Cut off the lowest 2.5% and the highest 2.5%. What is left is the **95% range**.

With only 10 pairs, the range is **0.00 to 1.00**, which is useless. Round 3 shows why: by chance it had only 2 Pass labels, so θ\* jumped to 1.00. **This is what the bootstrap is designed to show: too little test data gives a range so wide that it tells you nothing.**

**The homework's extra redraw, in round 2.** The homework tool also makes 1,000 picks from the 1,000 new-trace verdicts. Say this round picks 512 Pass, so p_obs\* = 0.512 instead of 0.50. Then θ\* = (0.512 + 1.00 − 1) / (0.80 + 1.00 − 1) = 0.512 / 0.80 = **0.64**, instead of 0.625.

#### At our real size (40 test pairs)

Inputs: TP 14, FN 2, FP 4, TN 20 (made up), and 500 Pass of 1,000 new traces (p_obs = 0.50). Estimate: θ = **0.471**. How the 20,000 θ\* values spread, with the homework's method (both pools redrawn, seed 7):

```text
θ* value     how many of the 20,000 rounds
0.00–0.20       81
0.20–0.25      126  #
0.25–0.30      367  ##
0.30–0.35    1,028  #######
0.35–0.40    2,359  ###############
0.40–0.45    4,054  ##########################
0.45–0.50    4,950  ################################   <- most rounds are near 0.47
0.50–0.55    3,614  #######################
0.55–0.60    1,962  #############
0.60–0.65      849  #####
0.65–0.70      328  ##
0.70–0.75      163  #
0.75–1.00      119
```

Cut off the lowest 500 and the highest 500 rounds. **Result: θ ≈ 0.47, 95% range 0.29 – 0.66.** The computer does the 20,000 rounds in less than a second.

#### The settings: how many rounds?

The bootstrap is **not a formula**. It is a **repeated simulation**, and these are its settings. You do not need to set them in HW5: the defaults are used.

| Setting | What it is | Homework `corrected_prevalence` | `judgy` |
|---|---|---|---|
| **Number of rounds** | How many times the round is repeated | `bootstrap_iterations=20000` | `bootstrap_iterations=20000` |
| **Size of each set** | Picks per pool in one round | **Not a choice:** always the size of the pool (40 and 1,000) | The same (test pairs only) |
| **Confidence level** | Which middle part of the θ\* values you keep | `confidence=0.95` | `confidence_level=0.95` |
| **Seed** | The start point of the random numbers | `seed=7`: the same inputs always give the same range | **None:** the range can change a little each run (section 4.5) |

- **More rounds make the range more stable, not narrower.** With few rounds (for example 100), the range changes a little each run, by luck. With 20,000 it is almost the same every time.
- **The width comes from the data**, not from the number of rounds: the number of test pairs, the judge's TPR and TNR, and the number of new traces (next part).
- **Rounds that are skipped:** a round is skipped if its new test set has no Pass labels or no Fail labels, because TPR\* or TNR\* cannot be counted. `judgy` (`src/judgy/core.py`) also skips a round when TPR\* + TNR\* − 1 ≤ 0. With 16 Pass and 24 Fail, this almost never happens.

#### What narrows the range

Same made-up judge, p_obs = 0.50, computed with the homework's method (seed 7):

| What changes | Values | 95% range for θ | Width |
|---|---|---|---|
| **A. Number of test pairs** (1,000 new traces) | 10 (the hand example above) | 0.00 – 1.00 | 1.00 |
| | 40 | 0.29 – 0.66 | 0.37 |
| | 80 | 0.35 – 0.60 | 0.25 |
| | 160 | 0.38 – 0.56 | 0.18 |
| | 400 | 0.40 – 0.54 | 0.14 |
| **B. Judge quality** (40 test pairs) | TPR 0.75, TNR 0.83 | 0.35 – 0.95 | 0.60 |
| | TPR 0.875, TNR 0.83 | 0.29 – 0.66 | 0.37 |
| | TPR 1.00, TNR 0.83 | 0.25 – 0.49 | 0.24 |
| | TPR 0.875, TNR 1.00 | 0.49 – 0.73 | 0.25 |
| **C. Number of new traces** (40 test pairs) | 50 | 0.20 – 0.75 | 0.55 |
| | 1,000 | 0.29 – 0.66 | 0.37 |
| | 10,000 | 0.30 – 0.66 | 0.36 |

- **A is the main lever:** more test pairs.
- **B:** a better judge, a higher TPR most of all. (In θ's formula, TPR is in the bottom of the fraction, so a small TPR makes θ jump.)
- **C:** few new traces add noise; after about 1,000, more do not help (section 4.5).

### 4.5 ⚠️ The homework's bootstrap vs. the reader's

| | Redraws the test pairs | Redraws the new-trace verdicts | Reports | Seed |
|---|---|---|---|---|
| **Homework:** `corrected_prevalence` | ✅ | ✅ | The **failure** rate, 1 − θ, and its range | 7 (same range each run) |
| **Reader:** Algorithm 1, `judgy`, the skill's `bootstrap_ci` | ✅ | ❌ (keeps p_obs fixed) | The **pass** rate, θ, and its range | None (`judgy`) |

**Two differences. Do not mix them up:**

1. **The difference you see: pass vs. failure.** `judgy` gives θ, the corrected **pass** rate. `corrected_prevalence` gives 1 − θ, the corrected **failure** rate, because in this repo label 1 means "the failure is present". The calculation is the same. Only the direction of the answer is different. To change one into the other, subtract from 1. For the range, also swap the two ends:

   ```text
   judgy:                 θ     = 0.60, range 0.50 – 0.70   (pass rate)
   corrected_prevalence:  1 − θ = 0.40, range 0.30 – 0.50   (failure rate)
                          low end  0.30 = 1 − 0.70 (θ's high end)
                          high end 0.50 = 1 − 0.50 (θ's low end)
   ```

   The helper also gives `corrected_pass_rate` (= θ), if you want the pass side.

2. **The difference in the method: what each round redraws.** This changes the **width** of the range. It is explained below.

**Why the homework's way is a little better:** θ has **two** sources of noise, the test pairs **and** the sample of new traces. p_obs is itself a rate from a sample, so it is noisy too:

| The judge says | p_obs | p_obs from another sample of the same size would probably be (95%) |
|---|---|---|
| 25 of 50 Pass | 0.50 | 0.37 – 0.63 |
| 500 of 1,000 Pass | 0.50 | 0.47 – 0.53 |

**Why the test pairs cause most of the width.** In one round, both pools get about the same **share** of repeats (about 36% of the items are not picked, and about 27% are picked 2 or more times). The difference is the **effect** of one extra pick:

- **Pool of 40 test pairs:** one more pick of "a Pass that the judge called Fail" moves TPR\* by about **6 points** (1 of 16 Pass labels).
- **Pool of 1,000 verdicts:** one more Pass verdict moves p_obs\* by only **0.1 point**.

So TPR\* and TNR\* jump a lot from round to round, and p_obs\* hardly moves.

The reader's way ignores this second noise. That is fine with many new traces: at about 1,000, the p_obs noise is already much smaller than the noise from the 40 test pairs, and both ways give almost the same range. With few new traces, the reader's range is **too narrow**, and the homework's range is more honest. "About 1,000" is a practical point for our test size, not a rule: any number of new traces works, but fewer gives a wider range.

**Does this still follow the handout?** Yes. The handout's optional step says to "use `validate-evaluator` to adjust the rate for judge errors using your test TPR and TNR". The homework helper uses the same method (the Rogan-Gladen correction plus a bootstrap range).

#### The seed: why the helper has one and `judgy` does not

**What a seed is.** The bootstrap needs random picks. A computer makes "random" numbers with a fixed rule that starts from a number. That number is the **seed**.

- **Same seed → same picks.** The 20,000 rounds are the same, so the range is the same each time you run it.
- **No seed →** the start number changes on each run. The picks change, so the range changes a little.

**Why one has a seed and the other does not.** It is a design choice, not a difference in the statistics.

- The homework helper is made for a course, where results must be **repeatable**. You must recalculate your numbers on camera, and they must match your report. So it uses `seed=7`.
- `judgy` is a small general library. It uses NumPy's shared random generator and has no seed setting. You can still make it repeatable: call `np.random.seed(7)` one time before you call `estimate_success_rate`.

**Which is better?**

- **For the accuracy of the range: neither.** With 20,000 rounds, two runs without a seed usually differ only in the third decimal place (for example 0.512 vs. 0.514). The seed does not make the range more correct.
- **For your work: the seed is better.**
  1. The same inputs always give the same numbers, so your report, your notes, and your recording agree.
  2. When the numbers change, you know that the data or the judge changed, not luck.
  3. Other people can check your result.

**Is it okay to use a seed?** Yes. It is normal practice in statistics and machine learning.

- **The picks are still random.** The seed does not choose "good" picks. It only fixes **which** random sequence is used. Each seed gives a sequence that is as random as any other.
- **It does not bias the result.** Seed 7 is not better or worse than seed 8 or no seed.
- **With 20,000 rounds, the seed has almost no effect.** With very few rounds (for example 100), the seed would matter more. That is one reason why the number of rounds is large.

**⚠️ When a seed is not okay:**

- ❌ **Seed shopping:** you try many seeds and keep the one that gives the range you like. This is a form of cheating, like tuning on test. Choose the seed **before** you see the result, and do not change it. Keep the default, 7.
- ❌ You use a seed to hide an unstable result, for example with only 100 rounds, where the range jumps a lot between seeds.

**A safe check, if you are not sure:** run the helper **one time** with 2 or 3 other seeds, only to look. If the ranges agree to about 2 decimal places, the result is stable. Then report the result with seed 7, not the result you liked most.

### 4.6 The tools for θ

| Tool | Where it is | You give it | It gives back |
|---|---|---|---|
| **`corrected_prevalence(judge_id)`** ← **we use this** | This repo, `analysis/helpers/reporting.py` (course staff) | Only the **judge ID**. It reads the saved test pairs and new-trace verdicts itself. | Raw rate, corrected **failure** rate (1 − θ), its range, the test TPR and TNR, the sizes, and a warning when the judge is too weak |
| `judgy` `estimate_success_rate(...)` | Python library by the course staff (`pip install judgy`); not installed here | Three 0/1 lists (1 = Pass) | θ, low end, high end |
| Skill script `bootstrap_ci(...)` | Code example in the `validate-evaluator` skill, step 8 | Test labels, test verdicts, p_obs | Low end, high end |

Extra features of the homework helper: it can compute θ for one group only (for example `trace_filter="role:merchant"`), and it refuses to run unless the judge is frozen and tested.

**Before `corrected_prevalence` can run:** (1) a **frozen** judge with a scored test split (Part D), and (2) that judge's verdicts on the new traces, from `run_judge(judge_id, split="store")`.

### 4.7 When can you trust θ?

#### A good judge makes θ more *certain*, not more *correct*

The correction removes the judge's bias even when the judge is mediocre. A weaker judge does not push θ to a wrong value; it makes θ's range **wider**. The reader (A.4): judge errors "mainly inflate uncertainty". So more test pairs and higher TPR and TNR give a **narrower** range around the right value.

#### The saved test pairs belong to one exact judge

Each time you measure new traces, you reuse the **same** saved test pairs:

1. Run the frozen judge on the new traces → p_obs.
2. p_obs + the saved test pairs → θ.
3. Bootstrap the saved test pairs (in the homework, also the new-trace verdicts) → θ's range.

The pairs describe **one exact judge**: one prompt **and** one model.

| Change | Saved pairs still valid? |
|---|---|
| New traces (next week, next release) | ✅ Yes. Reuse them. |
| You edit the judge prompt, even a little | ❌ No. Run the test again. |
| You switch the judge model | ❌ No. Run the test again. |
| The provider silently updates the model behind the same name | ❌ No, and you may not notice. Use a pinned, dated model version. |

The skill: "Re-validate after changing the judge prompt, switching models, or when production confidence intervals widen unexpectedly." The homework code keeps each judge version (`<mode>-v<N>`) with its own test results, so the pairs always stay with the judge that produced them.

#### ⚠️ The new traces must be like the test traces (the most important condition)

The formula assumes that **the judge is as good on the new traces as on the test set**. That is true only if the new traces are the same kind of traffic. The handout says the same: "sample new traces randomly from the same source".

**When it breaks:** the traffic changes, but the test set does not. For example:

- Many more merchant or support users than in the test set (our staff rule was tested on only 13 staff traces).
- A new feature, or a new kind of question that the test set did not have.
- A new agent version whose replies have a new style that the judge reads differently.

Then the judge's real TPR and TNR on the new traffic may be different. The bootstrap **cannot** see this, because it only redraws the **old** test pairs. The range still looks narrow, but it can be **narrow and wrong**.

**What to do:**

1. **Spot-check from time to time:** label a small random sample of new traces yourself (for example 20–30) and check that the judge still agrees with you at about the old TPR and TNR.
2. **Check by group:** compute θ per group (`trace_filter="role:merchant"`). If one group looks very different, check it by hand.
3. **If agreement drops, re-validate:** label new test cases from the new traffic and measure the judge again.

**In one sentence:** θ's range covers the noise of a **small** test set, but not a test set that no longer **looks like** the traffic.

---

## 5. Summary: every step

| Step | Homework tool | Inputs | Output | Model calls? |
|---|---|---|---|---|
| 1. Label | (you) | 100 traces | 100 labels | No |
| 2. Split | `split_labels` | 100 labels | train / dev / test | No |
| 3. Dev runs | `register_judge`, `run_judge(split="dev")`, `judge_alignment` | Prompt + 40 dev traces | TPR, TNR + Wilson, per version | **Yes** (40 per version) |
| 4. Test run | `freeze_judge`, `run_judge(split="test")`, `judge_alignment` | Frozen prompt + 40 test traces | **Honest** TPR, TNR + Wilson; the saved test pairs | **Yes** (40, once) |
| 5. Raw rate *(optional)* | `run_judge(split="store")` | Frozen judge + m new traces | p_obs | **Yes** (m) |
| 6. Correct *(optional)* | `corrected_prevalence` | p_obs + test TPR, TNR | θ (reported as 1 − θ) | No |
| 7. Bootstrap *(optional)* | `corrected_prevalence` | Saved test pairs + new-trace verdicts | θ's 95% range (reported as the range of 1 − θ) | No |

**Three lessons from the reader (A.4):**

1. The correction removes the judge's bias, even when the judge has many errors.
2. Judge errors mostly make the range **wider**; they do not move the corrected estimate.
3. A **higher TPR** narrows the range the most.

## 6. What this means for our Part C and Part D

- **Part C:** for each version, look at TPR **and** TNR on dev with their Wilson ranges, not accuracy. With 16 Pass and 24 Fail, a change such as 0.81 → 0.88 may be noise, so decide from the disagreements you read. Use the skill's 80% / 90% as a guide, not a pass mark. At most two revisions.
- **Part D:** freeze, run test once, and report the confusion counts, TPR, TNR, both Wilson ranges, and the class counts. Then decide whether you would use the judge, from the rates **and** their ranges. Section 3.7 shows how: name the use, read the low end of each range, and find the rate that limits the use. Compare test with dev: if test is much worse, follow section 3.6, and do not tune the prompt on the test mistakes.
- **Optional, after Part D:** θ and its range with `corrected_prevalence`, on new traces from the same source.

---

## 7. Self-test

Answer each question in your own words first, then open the model answer. The traps are the points that are easy to get wrong.

**The rounds** (concepts only, no arithmetic; the tools calculate the numbers): 1. The big picture and the sets · 2. TPR and TNR · 3. Wilson · 4. The correction and the bootstrap · 5. Conditions and tools

### Round 1: The big picture and the sets

**1.1 What are the two questions? Which one must come first, and why?**

<details><summary>Model answer</summary>

1. How good is the **judge**? (TPR and TNR, with Wilson ranges.)
2. How good is the **agent**? (θ, the true pass rate, with a bootstrap range.)

Question 1 comes first because question 2 **uses its numbers**. The correction formula needs TPR and TNR, so you cannot calculate θ before you know how large the judge's errors are.

</details>

**1.2 Give the steps from labels to the agent's pass rate, in order.**

<details><summary>Model answer</summary>

Label → stratified split (train / dev / test) → write the prompt with examples from train → run on dev, **read the disagreements**, revise (HW5: at most 2 revisions) → **freeze** → run on test **once** and report TPR, TNR and Wilson ranges → run the frozen judge on new traces → p_obs → correct with the **test** TPR and TNR → θ → bootstrap → θ's range.

**Trap:** test is **reported, not passed**. You report the test numbers if they are good or bad. If they are bad, see section 3.6.

</details>

**1.3 Give the job of each set. Why is it wrong to take the prompt examples from dev?**

<details><summary>Model answer</summary>

- **Train:** a source of examples that you copy into the prompt. Nothing is trained; the model does not learn from these traces.
- **Dev:** compare prompt versions, read the disagreements, and revise.
- **Test:** the honest score, one run, on a frozen judge.

Examples from dev cause **leakage**: the judge sees that dev trace **with its answer** in the prompt, so it gets it right for free, and the dev score is too good. It is also a form of overfitting to dev.

</details>

**1.4 The split is "stratified". What does that mean, and why does it matter for TPR and TNR?**

<details><summary>Model answer</summary>

Each set gets the **same share of Pass and Fail** as the whole pool. Our 100 labels are 40 Pass and 60 Fail, so each set is 40% Pass: train 8 / 12, dev 16 / 24, test 16 / 24.

- **Trap:** it is stratified by **label only**. It does **not** balance categories such as user role. That is why dev and test can still have a different mix (section 3.6, cause 3).
- **Why it matters:** TPR uses **only** the Pass traces, and TNR uses **only** the Fail traces. If test got only 3 Pass traces by chance, one trace would move TPR by 33 points, and the Wilson range for 3 of 3 is 0.44 – 1.00, which tells you almost nothing. With 0 Pass traces, TPR cannot be calculated.

</details>

**1.5 On dev, you find that your label is wrong. What do you do? What changes if it is a test trace?**

<details><summary>Model answer</summary>

**Dev:** correct the label, log the change and the reason, check whether the rule was unclear, check other traces with the same problem in **all** sets, then recompute.

**Test:** you can correct a real label error, but:

- Do **not** change the prompt.
- You do **not** rerun the judge. The verdicts do not change. You only **recompute** TPR and TNR.
- Log it, and report the score **before and after**.

**Trap:** you found the error because the judge **disagreed** with you. If you recheck only the disagreements, each fix can only move the score **up**, and the test score becomes too good. Recheck by the **rule**, also where the judge agreed, or at least recheck the full group of traces that the rule affects.

</details>

**1.6 Why do we freeze the judge before the test run? What does the code do without a freeze?**

<details><summary>Model answer</summary>

The test number must belong to **one exact prompt** that you did not change after you saw test. Without a freeze, you could look at test, change the prompt, and look again. That is tuning on test, and the score is no longer honest.

The code **refuses**: `run_judge(..., split="test")` raises a guard error if the version is not frozen. The freeze is one-way. To change the prompt, you register a **new version**, and it cannot run on test until you freeze it.

</details>

**1.7 Dev TPR 0.94, TNR 0.96. Test TPR 0.56, TNR 0.62. (a) The most likely cause? (b) What do you check first? (c) What must you not do?**

<details><summary>Model answer</summary>

- **(a)** Cause 1, an **overfit prompt**. Hamel: "about 95% of the time." Both rates fell by about 35 points after almost perfect dev scores. A different mix (cause 3) usually hurts one group or one rate, not both by this much.
- **(b)** First rule out chance (cause 2): compare the Wilson ranges. For example, dev 15 / 16 gives 0.72 – 0.99 and test 9 / 16 gives 0.33 – 0.77. They do not overlap, so the drop is real. Then **read the prompt** for rules that fit only one or two dev traces, or odd text that an AI added.
- **(c)** Do **not** change the prompt from the test mistakes. And do **not** only reshuffle and repeat (Hamel's "definition of insanity"): fix the cause first, then use Way A or Way B (section 3.6).

</details>

**1.8 HW5 has no pass mark. How do you decide whether to use the judge?**

<details><summary>Model answer</summary>

The handout: decide "based on the rates **and uncertainty**".

1. **The test TPR and TNR** (the rates).
2. **Their Wilson ranges** (the uncertainty). Look most at the **lower bound**, the worst value that is still believable.

Compare them with **what the judge will be used for**. Example: TNR 0.83, range 0.64 – 0.93, so the judge can miss up to 36% of the failures. To track trends, that is probably acceptable. To block a release automatically, it is probably not: check by hand before important decisions. The decision is your judgment, explained with the numbers.

</details>

### Round 2: TPR and TNR

**2.1 What does TPR measure, and what does TNR measure? Do they describe the judge or the agent?**

<details><summary>Model answer</summary>

- **TPR:** of all the traces **you** labeled Pass, the share that the judge **also** called Pass.
- **TNR:** of all the traces **you** labeled Fail, the share that the judge **also** called Fail.

They describe the **judge**, not the agent. **Trap:** TPR is not "the true pass rate". θ is the agent's true pass rate.

</details>

**2.2 The judge says Pass on a trace that you labeled Fail. (a) Which cell? (b) A missed failure or a false alarm? (c) Which rate does it lower?**

<details><summary>Model answer</summary>

- **(a) FP**, a false positive.
- **(b)** A **missed failure**.
- **(c)** It lowers **TNR**.

**How to read the names:** the **second letter** (P or N) = what the **judge** said; the **first letter** (T or F) = was the judge **right**. The judge said Pass (P) and was wrong (F): **FP**.

```text
                  You: Pass                        You: Fail
Judge: Pass        TP                               FP  ← missed failure (lowers TNR)
Judge: Fail        FN  ← false alarm (lowers TPR)   TN
```

</details>

**2.3 TPR = TP / (TP + FN). What does the bottom count: your Pass labels, or the judge's Pass verdicts? Why does it matter?**

<details><summary>Model answer</summary>

**All the traces that YOU labeled Pass.** TP = you Pass, judge Pass. FN = you Pass, judge Fail. Together: all your Pass labels (16 in our test set). In the same way, TNR divides by all **your** Fail labels (24).

**Trap:** the judge's Pass verdicts are TP + FP. That is **precision**, a different measure that we do not use.

Why it matters:

1. Your labels are the truth. TPR asks how the judge treats the **real** Passes.
2. The Wilson range for TPR uses n = your Pass count. The wrong n gives the wrong range.
3. The correction formula needs exactly this TPR.

</details>

**2.4 Our saved labels use 1 = Fail, but "positive" means Pass. If you treat 1 as positive, what happens?**

<details><summary>Model answer</summary>

TPR and TNR **change places**: the number that you call "TPR" is really TNR. In the example, you would report TPR 0.833 and TNR 0.875 instead of 0.875 and 0.833, and θ would also be wrong. The homework helpers convert the direction for you. The risk is real only when you calculate by hand or read the raw files.

</details>

**2.5 Why is accuracy alone not enough? Give a useless judge with 60% accuracy on our test set (16 Pass, 24 Fail).**

<details><summary>Model answer</summary>

Accuracy = (TP + TN) / all traces. A judge that **always says Fail**:

```text
                  You: Pass (16)   You: Fail (24)
Judge: Pass         0 (TP)           0 (FP)
Judge: Fail        16 (FN)          24 (TN)

Accuracy = (0 + 24) / 40 = 60%     looks "okay"
TPR      = 0 / 16       = 0.00     it never recognizes a good reply
TNR      = 24 / 24      = 1.00     it fails everything, so it "catches" every failure
```

Accuracy follows the **larger class** (we have more Fails), so it hides that the judge is useless. TPR and TNR show it at once. Also, TPR + TNR − 1 = 0, so the correction formula divides by 0 and θ cannot be calculated.

</details>

**2.6 Which error type pushes p_obs up, and which pushes it down? Why does that mean we need TPR and TNR separately?**

<details><summary>Model answer</summary>

- The judge calls **real Fails "Pass"** (missed failures, the 1 − TNR part) → p_obs goes **up**.
- The judge calls **real Passes "Fail"** (false alarms, the 1 − TPR part) → p_obs goes **down**.

The two errors push in **opposite** directions, so you must know the size of **each**. Two judges with the same 85% accuracy can push p_obs in opposite directions, and accuracy cannot show which. That is why the correction formula uses TPR and TNR separately.

**Trap:** a TP is not an error. More TPs is the judge being right, not one of the two errors.

</details>

### Round 3: Wilson

**3.1 Dev TPR is 14 of 16 = 0.875, with a Wilson range of 0.64 – 0.97. In plain words, what does the range tell you?**

<details><summary>Model answer</summary>

"From only 14 of 16, the judge's real TPR could be weak (64%) or excellent (97%). 16 traces cannot tell which."

- **The lower bound (0.64):** the worst believable case. The judge could call up to 36% of **good** replies "Fail".
- **Trap:** a low TPR means **false alarms** (real Passes called Fail), not missed failures. Missed failures come from a low **TNR**. TPR goes with false alarms; TNR goes with missed failures.
- **Do not forget the upper bound (0.97):** the range says "we do not know yet", not only "it could be bad".

</details>

**3.2 "95%" in "95% Wilson range": is it a target for TPR? If not, what is it, and what does it mean?**

<details><summary>Model answer</summary>

**It is not a target.** It is the **confidence level**, a setting of the method.

**How to say it:** "I am 95% confident that the judge's **real** TPR is between 0.64 and 0.97." This is the normal way to say it, and you can use it in a report.

**What is "in the range":** the judge's **real** TPR, the TPR that it would get on all possible Pass traces, not only our 16. It is fixed, but unknown. The range does **not** mean "95% of the verdicts are correct", and it does **not** mean "the next measured TPR will be in this range 95% of the time".

**Why "95%": the method is a net.**

```text
Repeat the full check 100 times, each time with 16 NEW Pass traces:

check  1:   |-------•-------|        catches the real TPR ✅
check  2:      |------•------|       ✅
check  3:                |----•----|  misses it ❌
...
check 100:   |-------•------|        ✅

          ↑ the real TPR (fixed, unknown)

About 95 of the 100 nets catch it. About 5 miss it.
```

- Each check gives a **different** range, because each set of 16 traces is a little different.
- The **method** catches the real value about 95 times in 100. That is the "95%".
- **Your one range** either contains the real TPR or it does not, and you cannot know which. You trust it because the method is right 95% of the time.

**Changing the level:** 99% gives a wider net (it misses less, but it tells you less). 80% gives a narrower net (it misses more). 95% is the usual balance, and the handout asks for it.

**Trap:** "cut 2.5% from each end" is how the **bootstrap** makes its range (section 4.4). **Wilson is a formula**: no rounds, no sorting, no cutting. The 95% goes into the formula as z = 1.96.

</details>

**3.3 You want a narrower range. Which helps: (a) a better prompt, or (b) more labeled traces? Why?**

<details><summary>Model answer</summary>

**(b) More labeled traces.** With few traces, one trace moves the rate a lot (1 of 16 = 6 points), so the rate is noisy and the range is wide. More traces give less noise.

A better prompt changes the **rate**. The width changes only a little. To halve the width, you need about **4 times** as many traces (section 3.3: 16 → 0.33 wide, 80 → 0.15, 400 → 0.07).

</details>

**3.4 On dev, v0 has TPR 0.81 (0.57 – 0.93) and v1 has TPR 0.88 (0.64 – 0.97). Is v1 better? How do you decide whether to keep v1?**

<details><summary>Model answer</summary>

**The numbers do not show that v1 is better.**

**Look at the overlap, not only the lower bounds.** Each range = all the values that are believable for that version. Draw both on one line:

```text
             0.5      0.6      0.7      0.8      0.9      1.0
              |--------|--------|--------|--------|--------|
v0  (13/16)          [0.57 ============•=============== 0.93]
v1  (14/16)              [0.64 ===========•================ 0.97]
                             ↑                          ↑
                             └──── both believable ─────┘
                                 (0.64 to 0.93)
```

- Every value from 0.64 to 0.93 is believable for **both** versions. Both could really be 0.80, and v1 only got one lucky trace.
- The difference is **one trace** (13 vs. 14 of 16).
- **Trap:** "v1 has a higher lower bound" only repeats "v1 has a higher rate". When the rate goes up by one trace, the **whole** range moves up a little, both ends. It does not show that the difference is real.

**A rough rule:**

| What you see | What you can say |
|---|---|
| The ranges overlap a lot (as here) | You cannot tell the difference. It can be chance. |
| The ranges do not overlap | The difference is very probably real. |
| A small overlap | Unclear. Look at the traces. |

**How to decide: compare trace by trace.** Both versions ran on the **same** 40 dev traces. For example: v1 fixed 2 traces that v0 got wrong, and broke 1 that v0 got right → net +1, which matches 13 → 14. Then read those traces:

1. Did v1 fix the **cause** that you found in v0 (it applies the rule correctly now)?
2. Why did the broken trace break? Did v1 cause **new** disagreements?
3. Did **TNR** stay the same or get better? A revision can raise TPR and lower TNR.

Keep v1 if the traces show a real fix, not only because the number went up. **With 16 Pass and 24 Fail, the numbers alone cannot compare two versions. The disagreements decide.**

</details>
