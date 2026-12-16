# How an LLM judge gives you a number you can trust

A study note for HW5. Written by the agent, 2026-12-16, for the student.

Sources:
- Course reader `eval-read.pdf`: section 2.11 (splits), 2.12 (TPR/TNR), 2.13 (true success rate), and Appendix A.2–A.4.
- HW5 handout `homework/module-2/hw5.md`, Parts C and D (Wilson intervals).
- Course code `analysis/helpers/reporting.py` (`corrected_prevalence`).
- Course skill `validate-evaluator` (github.com/ai-evals-course/evals-skills): the 80% / 90% targets and the fix table.
- TA notes, HW5 session 6 Nov (course notes folder).

All numbers in the examples were computed with code. The judge results in the examples are **made up**, to show the method. Our real judge has not run yet.

---

## 0. The goal, in one sentence

> **Estimate the agent's true pass rate on traces that nobody labeled, with an honest range.**

You are right that this is the end output. But you cannot get it directly. The judge makes errors, so you must first measure the judge. That gives two questions, in this order:

| # | Question | Number | Its range | Inputs |
|---|---|---|---|---|
| **1** | How good is the **judge**? | TPR, TNR | **Wilson** interval | Your labels + the judge's verdicts on the **same** traces (dev, then test) |
| **2** | How good is the **agent**? | **θ** (theta), the corrected true pass rate | **Bootstrap** interval | The judge's verdicts on **unlabeled** traces + the 40 test pairs from question 1 |

In HW5, question 1 is **required** (Parts C and D). Question 2 is **optional** (prevalence estimation).

---

## 1. The words

| Word | Meaning | Example |
|---|---|---|
| **Label** (y) | **Your** verdict on one trace. The truth for our purposes. | full-022: Pass |
| **Prediction** (ŷ) | **The judge's** verdict on the same trace | Judge says: Pass |
| **Pair** | (label, prediction) for one trace | (Pass, Pass) |
| **Positive** | Pass (in this course) | |
| **Negative** | Fail | |

**The four results of one pair**

| | You said **Pass** | You said **Fail** |
|---|---|---|
| Judge says **Pass** | ✅ TP: agree | ❌ FP: the judge **missed a failure** |
| Judge says **Fail** | ❌ FN: a **false alarm** | ✅ TN: agree |

---

## 2. Question 1: how good is the judge?

### 2.1 TPR and TNR

```text
TPR = TP / (TP + FN)
    = Passes the judge also called Pass / all traces you called Pass
```

```text
TNR = TN / (TN + FP)
    = Fails the judge also called Fail / all traces you called Fail
```

**A common error:** TPR is **not** "true pass rate". It is the judge's **hit rate on your Passes**. It describes the judge, not the agent.

**Example (made up), on our test set of 16 Pass and 24 Fail:**

| | You: Pass (16) | You: Fail (24) |
|---|---|---|
| Judge: Pass | **14** (TP) | 4 (FP) |
| Judge: Fail | 2 (FN) | **20** (TN) |

- TPR = 14 / 16 = **0.875**: the judge recognizes 87.5% of good replies.
- TNR = 20 / 24 = **0.833**: the judge catches 83.3% of bad replies.

**Why two numbers, not one "accuracy":** accuracy here = (14 + 20) / 40 = 85%. But a judge that **always** says Fail gets 24 / 40 = 60% with TNR = 1.0 and TPR = 0. One number hides which kind of error the judge makes. Section 3 shows that the two kinds of error push the agent's pass rate in **opposite** directions, so we need both.

### 2.2 Why dev and test both give TPR and TNR

| Set | Size | What you do | Why |
|---|---|---|---|
| Train | 20 | Take prompt examples from it | The judge may "see" these, so they cannot measure it |
| Dev | 40 | Run each prompt version; read each disagreement; revise | Compare versions. But you **tuned** the prompt to these 40, so the dev score is a little too good |
| Test | 40 | Run the **frozen** judge **once** | The judge never "trained" on these. This is the **honest** TPR and TNR |

The test TPR and TNR are the ones you report, and the ones question 2 uses.

### 2.3 Why a range (Wilson) and not only TPR

**The problem:** 0.875 came from only 16 cases. Imagine that you label another 16 Pass replies. By chance, the judge may get 13 right (0.81) or 16 right (1.0). So 0.875 is **one noisy estimate** of the judge's real hit rate.

The interval answers: **"Which real hit rates are believable, given 14 of 16?"**

- If the range is **0.64 to 0.97**, the judge could really be weak (64%) or excellent (97%). You do not know yet.
- With the same 87.5% from more cases, the range becomes narrow:

| Result | TPR | 95% Wilson range | Width |
|---|---|---|---|
| 14 of 16 | 0.875 | 0.640 – 0.965 | 0.33 |
| 70 of 80 | 0.875 | 0.785 – 0.931 | 0.15 |
| 350 of 400 | 0.875 | 0.839 – 0.904 | 0.07 |

**This is why the handout asks for it:** TPR alone says "87.5%". TPR + Wilson says "probably between 64% and 97%, because we checked only 16". Then the decision "can I trust this judge?" is honest. The handout's own example is TNR 16 / 20 = 0.80, with a range of about 0.58 to 0.92.

### 2.4 The Wilson formula, step by step

**Inputs:** k = number correct, n = number of cases, z = 1.96 (the value for 95%).

You use the **same formula twice**, with different inputs:

| Interval | k | n | Example |
|---|---|---|---|
| Wilson for **TPR** | TP (Passes the judge got right) | all traces you labeled Pass | k = 14, n = 16 |
| Wilson for **TNR** | TN (Fails the judge got right) | all traces you labeled Fail | k = 20, n = 24 → 0.641 – 0.933 |

```text
p̂      = k / n
d      = 1 + z² / n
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

**What the formula does, in words:**
- The `p̂(1−p̂)/n` part is the normal "noise" of a rate from n cases. A bigger n gives less noise.
- The `z²/2n` and `z²/4n²` parts pull the center a little toward 0.5. They make the range sensible when n is small or the rate is near 0 or 1.

**What "95%" means**

"A 95% Wilson confidence interval" means: the Wilson method, set to a **95% confidence level**.

- **It is not a target.** It does not mean that TPR or TNR must be 95%, or that the range must reach 95%.
- **It is a setting of the method.** It decides how wide the range is. In the formula, 95% is the
  number z = 1.96.
- **What it promises:** if you repeated the whole check many times, with new labeled cases each
  time, about 95 of every 100 ranges would contain the judge's real hit rate.
- **A higher level gives a wider range.** For 14 of 16, a 99% range would be wider than
  0.64 – 0.97, because it must be "more sure". 95% is the usual choice, and the handout asks for it.

### 2.5 Is Wilson optional? (the reader vs. the handout)

- The **course reader** does not mention Wilson. It reports TPR and TNR as single numbers, and uses its only confidence interval (the bootstrap) for θ in question 2.
- The **HW5 handout** adds Wilson and **requires** it: "calculate a 95% Wilson confidence interval for each rate" (Part C), and report "TPR, TNR, intervals" (Part D).

**Why have any interval here at all, when the reader does not?** The reader does handle the
uncertainty, but **at the end**: the bootstrap for θ (section 3.5) resamples the test pairs, so the
noise in TPR and TNR shows up in θ's range. It also asks for 30–50 examples of each class per set,
to keep that noise small. HW5 makes question 2 optional and has only 16 and 24 per class in test.
If you stop after question 1, nothing would show how uncertain TPR and TNR are. The Wilson range
fills that gap.

So for HW5, Wilson is **required**. It is the handout's way to show the uncertainty in question 1 when you do not do the optional question 2.

---

### 2.6 How to use the Wilson range: targets, decisions, and fixes

**The targets come from the skill, not from the handout.**

| Source | What it says |
|---|---|
| `validate-evaluator` skill | **Target:** TPR > 90% **and** TNR > 90% on dev. **Minimum acceptable:** both > 80%. |
| TA, HW5 session (6 Nov) | About 90% TPR and 80–85% TNR is good enough (a guide, not a rule) |
| HW5 handout | **No number.** "Explain whether you would use the judge based on the rates **and uncertainty**." |

So in HW5 nobody grades you against 80% or 90%. You **decide** whether you would use the judge, and you must justify that decision with both the rate and its range.

**What the range adds to the target.** Compare the TPR with the target, and use the range to say how sure you are:

| Where the range sits (example target 80%) | Example | What you can say |
|---|---|---|
| The whole range is **above** the target | 0.86 – 1.00 | "Above 80%, and we are sure of it." |
| The range **crosses** the target | 0.64 – 0.97 | "Probably above 80%, but our sample is too small to be sure." |
| The whole range is **below** the target | 0.44 – 0.79 | "Below 80%, for sure. Fix the judge." |

**An important fact for our sample sizes.** Each row is the best or near-best result possible with our test set:

| Result | Rate | 95% Wilson range |
|---|---|---|
| 16 of 16 Pass right | 100% | 0.81 – 1.00 |
| 15 of 16 | 94% | 0.72 – 0.99 |
| 24 of 24 Fail right | 100% | 0.86 – 1.00 |
| 22 of 24 | 92% | 0.74 – 0.98 |

Even a **perfect** judge cannot show a lower edge above 90% with 16 Pass cases. The range tells you the honest truth: with this little data, you can show "probably good", not "proven above 90%". That is a limit of the sample, not of your judge. You write it in the report as a limit.

**The three uses in practice**

1. **Part C, comparing versions.** v0 has TPR 0.81 (0.57 – 0.93) and v1 has 0.88 (0.64 – 0.97). The ranges overlap almost fully, so the gain may be chance. Do not keep a revision only because of a small number change. Keep it because the **disagreements** you read show that it fixed a real problem.
2. **Part D, the decision.** Report: "TPR 0.88 (0.64 – 0.97), TNR 0.83 (0.64 – 0.93), on 16 Pass and 24 Fail." Then: "Both rates are above the skill's 80% minimum, but the lower edges are near 64%. I would use the judge to track trends, and I would check by hand before any important decision." That is the kind of answer the handout asks for.
3. **Planning more labels.** A wide range means that you need more labeled cases. More cases is the **only** way to make it narrower. A better prompt changes the rate, not the width.

**What to do when the numbers are not good (the skill's table, plus the handout's three causes)**

First read **every** disagreement, and decide which cause it has:

| Cause | Fix |
|---|---|
| The judge is wrong | Change the prompt (clearer rule, better example from train) |
| **Your label** is wrong | Correct the label (dev only), log it, recompute |
| The rule is unclear | Make the definition clearer, then recheck the labels it affects |

Then, if a rate stays low:

| Problem | Fix (from the skill) |
|---|---|
| TPR and TNR both low | Use a more capable judge model |
| One low, one acceptable | Read the disagreements of the low one only |
| Both stop improving below target | Split the rule into smaller checks, one judge each |
| Wrong on one type of input (for example staff users) | Add a targeted example from **train** |
| Your labels seem inconsistent | Re-examine the labels; the rule may need work |

| Problem with the **range** | Fix |
|---|---|
| The range is too wide to decide | Label more cases. Nothing else makes it narrower. In HW5 we cannot add more now, so we report it as a limit. |

In HW5 you have at most **two** revisions. If the rates are still low after that, you do not keep going: you report the result, the likely cause, and what you would do next. That is an accepted result.

---

## 3. Question 2: how good is the agent? (optional in HW5)

### 3.1 θ (theta): what it is

**θ = the share of the agent's replies that a human (you) would label Pass.** It is the agent's **true pass rate**. You cannot measure it directly unless you label every trace yourself.

### 3.2 Step A: the raw rate

**Inputs:** the frozen judge's verdicts on m new, **unlabeled** traces.

```text
p_obs = k / m = traces the judge called Pass / all new traces
```

Example: m = 1,000 new traces; the judge calls k = 500 Pass, so p_obs = **0.50**.

The cost: one judge call per new trace (1,000 calls). This is the only step that calls the model.

### 3.3 Step B: why 50% is wrong

The judge makes two kinds of error, and they push in **opposite** directions:

- It calls some **real Passes** "Fail" (it misses 1 − TPR of them). This pushes p_obs **down**.
- It calls some **real Fails** "Pass" (it lets through 1 − TNR of them). This pushes p_obs **up**.

So the judge's 50% is a **mix** of real Passes it caught and real Fails it missed.

### 3.4 Step C: the correction formula, and where it comes from

**Write down what the judge does** if the true rate is θ:

```text
p_obs  =  TPR × θ          +  (1 − TNR) × (1 − θ)
          ↑                    ↑
          real Passes it      real Fails it wrongly
          calls Pass          calls Pass
```

**Solve for θ** (simple algebra):

```text
θ = (p_obs + TNR − 1) / (TPR + TNR − 1)
```

This is the **Rogan-Gladen correction** (reader equation 2.2). It runs the judge's error **backwards**: "which true rate would make this judge show 50%?"

**Inputs:** p_obs (step A), TPR and TNR (**from test**, question 1).

**Example:** p_obs = 0.50, TPR = 0.875, TNR = 0.833:

```text
θ = (0.50 + 0.833 − 1) / (0.875 + 0.833 − 1) = 0.333 / 0.708 = 0.471
```

**Check that it makes sense,** with 1,000 traces and θ = 47.1%:

| | Real Pass: 471 | Real Fail: 529 | Total |
|---|---|---|---|
| Judge calls Pass | 471 × 0.875 = **412** | 529 × (1 − 0.833) = **88** | **500** (= 50%) ✅ |

So a judge with these error rates **would** show 50% when the truth is 47%. The correction finds that truth.

**More examples with the same judge:**

| Judge says (p_obs) | 30% | 40% | 50% | 60% | 70% | 85% |
|---|---|---|---|---|---|---|
| Corrected θ | 18.8% | 32.9% | 47.1% | 61.2% | 75.3% | 96.5% |

**When it fails:** if TPR + TNR − 1 ≈ 0 (for example TPR = TNR = 0.5), the judge is a coin toss and the bottom of the fraction is near 0. The code then refuses ("judge accuracy too low"). Results outside 0–1 are clipped to 0–1.

### 3.5 Step D: the bootstrap range for θ

#### 3.5.1 The problem it solves

θ = 47% came from **two** sources (section 3.4):

| Part of the formula | Value | Comes from | How sure is it? |
|---|---|---|---|
| p_obs | 0.50 | The judge on **1,000 unlabeled** traces | Quite sure: 1,000 is a lot |
| TPR, TNR | 0.875, 0.833 | Your labels vs. the judge on only **40 test** pairs | **Not sure**: 40 is few (see the Wilson ranges in section 2.3) |

```text
θ = (p_obs + TNR − 1) / (TPR + TNR − 1) = (0.50 + 0.833 − 1) / (0.875 + 0.833 − 1) = 0.47
       ↑        ↑            ↑      ↑
  1,000 traces  └── 40 test pairs ──┘
```

So the **weak part** of θ is TPR and TNR. If you had labeled a **different** 40 test traces, the judge would have scored a bit differently there. TPR and TNR would be a bit different, so θ would be a bit different, **even with the same 50% on the 1,000 traces**. You have only **one** test set, so you cannot see how much θ would move.

**The bootstrap's idea:** make many "other test sets that we could have had" **from the one test set that we have**, and see how much θ moves across them.

How do you make another test set from the one you have? **Draw from it at random, with replacement**:

- "At random": each draw picks any of the 40 pairs, with equal chance.
- "With replacement": a picked pair goes back into the pool, so it can be picked again.
- Draw 40 times. The result is a new set of 40 pairs. Some real pairs appear 2 or 3 times, and some do not appear at all. So the mix of agreements and disagreements is a little different each time, as with a real new test set.

There are **no model calls**. You only re-count pairs that you already have.

#### 3.5.2 The inputs

| # | Input | Where it comes from | Example |
|---|---|---|---|
| 1 | **The test pairs**: for each test trace, (your label, the judge's verdict) | The one test run in Part D | 40 pairs |
| 2 | **The judge's verdicts on the unlabeled traces** | Running the frozen judge on new traces | 1,000 verdicts, 500 of them Pass |

That is all. TPR, TNR, p_obs and θ are **calculated from** these inputs. They are not inputs themselves.

You do not need to know which trace is which. For input 1, the 4 confusion counts are enough (for example TP 14, FN 2, FP 4, TN 20), because they rebuild the same 40 pairs. For input 2, the two numbers m and k are enough.

#### 3.5.3 A small example you can check by hand (10 test pairs)

To make it easy to follow, use only **10** test pairs. 1 = Pass, 0 = Fail.

| Pair # | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Your label | Pass | Pass | Pass | Pass | Fail | Fail | Fail | Fail | Fail | Fail |
| Judge | Pass | Pass | Pass | **Fail** | Fail | Fail | Fail | Fail | Fail | **Pass** |
| Agree? | ✅ | ✅ | ✅ | ❌ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |

And on 1,000 unlabeled traces, the judge says 500 Pass, so **p_obs = 0.50**.

**Step 1: the estimate, from the real pairs**

- TPR = 3 of 4 Pass right = 0.75
- TNR = 5 of 6 Fail right = 0.833
- θ = (0.50 + 0.833 − 1) / (0.75 + 0.833 − 1) = 0.333 / 0.583 = **0.571**

**Step 2: one bootstrap draw.** Pick 10 pair numbers at random, with replacement. These are real draws from the code:

| Draw | Pair numbers picked | Pass labels in the draw | Fail labels in the draw | TPR\* | TNR\* | θ\* |
|---|---|---|---|---|---|---|
| 1 | 9, 1, 2, 3, 2, 9, 9, 6, 1, 1 | 1, 2, 3, 2, 1, 1 → 6, all right | 9, 9, 6, 9 → 4, all right | 6/6 = 1.00 | 4/4 = 1.00 | **0.50** |
| 2 | 4, 5, 7, 5, 3, 2, 7, 8, 1, 2 | 4, 3, 2, 1, 2 → 5, one wrong (#4) | 5, 7, 5, 7, 8 → 5, all right | 4/5 = 0.80 | 5/5 = 1.00 | **0.625** |
| 3 | 5, 4, 9, 6, 5, 5, 7, 6, 2, 8 | 4, 2 → 2, one wrong (#4) | 5, 9, 6, 5, 5, 7, 6, 8 → 8, all right | 1/2 = 0.50 | 8/8 = 1.00 | **1.00** |
| 4 | 8, 10, 8, 3, 4, 7, 7, 7, 9, 3 | 3, 4, 3 → 3, one wrong (#4) | 8, 10, 8, 7, 7, 7, 9 → 7, one wrong (#10) | 2/3 = 0.67 | 6/7 = 0.857 | **0.68** |

How to read draw 2: pair #4 (a Pass that the judge called Fail) was picked once, and pair #10 (a Fail that the judge called Pass) was not picked. So in this draw the judge looks perfect on Fails (TNR\* = 1.00) and a little weak on Passes (TPR\* = 0.80). θ\* = (0.50 + 1.00 − 1) / (0.80 + 1.00 − 1) = 0.50 / 0.80 = 0.625.

**Step 3: repeat** step 2 many times (20,000 is the usual number). Each draw gives one θ\*.

**Step 4: the range.** Sort all the θ\* values. The value 2.5% from the bottom is the low end. The value 2.5% from the top is the high end. The middle 95% of the θ\* values is the **95% range**.

With only 10 pairs, the range is **0.00 to 1.00**: completely useless. Draw 3 shows why: by chance it had only 2 Pass labels, so TPR\* jumped to 0.50 and θ\* to 1.00. With so few pairs, each draw can look very different. **This is exactly what the bootstrap is designed to show: too little test data gives a range so wide that it tells you nothing.**

#### 3.5.4 The same method at our real size (40 test pairs)

Inputs: TP 14, FN 2, FP 4, TN 20 (made up), and p_obs = 0.50.

- Estimate: θ = **0.471** (section 3.4).
- 20,000 draws of 40 pairs each. How the θ\* values spread:

```text
θ* value     how many of the 20,000 draws
0.15–0.20       36
0.20–0.25      103
0.25–0.30      355  ##
0.30–0.35      920  ######
0.35–0.40    2,443  ################
0.40–0.45    4,309  ############################
0.45–0.50    4,949  ################################   <- most draws are near 0.47
0.50–0.55    3,578  #######################
0.55–0.60    1,972  #############
0.60–0.65      760  #####
0.65–0.70      283  #
0.70–0.75      142
0.75–0.80       64
0.80–0.85       30
```

- Cut off the lowest 2.5% (500 draws) and the highest 2.5% (500 draws). What is left runs from **0.30 to 0.66**.
- **Result: θ ≈ 0.47, 95% range 0.30 – 0.66.**

The computer does all 20,000 draws in about 0.1 seconds.

#### 3.5.5 What makes the range narrower

Computed with the same made-up judge, p_obs = 0.50:

| What changes | Values | 95% range for θ | Width |
|---|---|---|---|
| **A. Number of test pairs** (1,000 unlabeled) | 10 | 0.00 – 1.00 | 1.00 |
| | 40 | 0.29 – 0.66 | 0.37 |
| | 80 | 0.35 – 0.60 | 0.25 |
| | 160 | 0.38 – 0.56 | 0.18 |
| | 400 | 0.41 – 0.54 | 0.13 |
| **B. Judge quality** (40 test pairs) | TPR 0.75, TNR 0.83 | 0.35 – 0.95 | 0.60 |
| | TPR 0.875, TNR 0.83 | 0.29 – 0.66 | 0.37 |
| | TPR 1.00, TNR 0.83 | 0.25 – 0.49 | 0.24 |
| | TPR 0.875, TNR 1.00 | 0.49 – 0.73 | 0.25 |
| **C. Number of unlabeled traces** (40 test pairs) | 50 | 0.20 – 0.75 | 0.55 |
| | 1,000 | 0.29 – 0.66 | 0.37 |
| | 10,000 | 0.30 – 0.66 | 0.36 |

- **A is the main lever:** more test pairs.
- **B:** a better judge, a higher TPR most of all.
- **C:** have at least about 1,000 unlabeled traces. After that, more does not help.

#### 3.5.6 The tools that do this for you

You never write the 20,000-draw loop by hand. Three tools do the same calculation.

**Where each tool comes from**

| Tool | Where it is | Who wrote it | Already exists? |
|---|---|---|---|
| **Course helper** `corrected_prevalence(judge_id)` | **In this repo:** `analysis/helpers/reporting.py`. Exported from `analysis.helpers`, the same place as `split_labels`, `run_judge` and `judge_alignment`. | The course staff (Shreya Shankar, Hamel Husain), as part of the Cartwheel codebase | ✅ Yes. Nothing to write. |
| **`judgy`** `estimate_success_rate(...)` | A small Python library (`pip install judgy`, github.com/ai-evals-course/judgy). The reader's code in section 2.14 / A.4.1. | The course staff | Yes, but not installed in this repo |
| **Skill script** `bootstrap_ci(...)` | A code example in the `validate-evaluator` skill, step 8. You copy it into your own script. | The course staff | Only as an example |

**What each one needs, and gives back**

| Tool | You give it | It gives back |
|---|---|---|
| Course helper | Only the **judge ID**. It reads the saved test pairs and the saved unlabeled verdicts itself. | Raw rate, **corrected failure rate** (= 1 − θ), the range, the test TPR and TNR, the sizes, and a warning when TPR + TNR is too close to 1 |
| `judgy` | Three lists of 0/1 (1 = Pass): test labels, test verdicts, unlabeled verdicts | θ, low end, high end |
| Skill script | Test labels, test verdicts, and p_obs (one number) | Low end, high end |

**The one real difference in the method**

| | Redraws the test pairs | Redraws the unlabeled verdicts |
|---|---|---|
| Course helper | ✅ | ✅ |
| Reader / `judgy` / skill script | ✅ | ❌ (keeps p_obs fixed) |

The course helper counts **both** sources of noise (section 3.6.2), so it is a little more complete. The reader's method is not wrong. It is a simpler version that assumes many unlabeled traces, where the p_obs noise is very small. With about 1,000 or more unlabeled traces, both give almost the same range. With few traces, the course helper gives a wider and more honest range.

**Which one to use in this repo: the course helper.** Reasons:

1. It is already here and works with our saved files (`analysis/state_hw5/`). There is no copying of 0/1 lists by hand, so no risk of mixing up labels.
2. It handles the label direction for us. The saved labels use 1 = Fail, and the formulas use 1 = Pass. The helper converts them. With `judgy` or the skill script, you would have to flip them yourself.
3. It has safety checks. It refuses a judge that is not frozen, and it refuses when there is no scored test split. It warns when the judge is too weak for the correction.
4. It can compute θ for one group only, for example `trace_filter="role:merchant"` (section 3.6.3).
5. It counts both sources of noise.

**What the handout says:** the optional step "Estimate failure prevalence" says to "use `validate-evaluator` to adjust the rate for judge errors using your test TPR and TNR". The course helper uses the **same method** as the skill (the Rogan-Gladen correction and a bootstrap range), so using it follows the handout. The handout also says to "sample new traces randomly from the same source", which is the warning in section 3.6.3.

**Before the course helper can run, it needs two things:**

1. A **frozen** judge with a scored test split (Part D).
2. The frozen judge's verdicts on the unlabeled traces, from `run_judge(judge_id, split="store")`.

#### 3.5.7 The saved test pairs are valid only for one exact judge

Each time you measure new traces, you reuse the **same** saved test pairs:

1. Run the frozen judge on the new unlabeled traces → p_obs.
2. p_obs + the saved test pairs → θ.
3. Bootstrap the saved test pairs → θ's range.

**The condition:** the saved pairs describe **one exact judge**, meaning one prompt **and** one model. If you change either, the old pairs no longer tell you how the judge behaves. You must run the new judge on the test set again, to get new pairs (and new TPR and TNR).

| Change | Are the saved pairs still valid? |
|---|---|
| New unlabeled traces (next week, next release) | ✅ Yes. Reuse them. |
| You edit the judge prompt, even a little | ❌ No. Run the test again. |
| You switch the judge model | ❌ No. Run the test again. |
| The provider silently updates the model behind the same name | ❌ No, and you may not notice. Use a pinned, dated model version. |

This comes from the validate-evaluator skill: "Re-validate after changing the judge prompt, switching models, or when production confidence intervals widen unexpectedly", and pin exact model versions because providers update models without notice. The course code helps here: every judge version has its own ID (`<mode>-v<N>`) with its own saved test results, so the pairs always stay with the judge that produced them.

#### 3.5.8 Short answers to your earlier questions

- **"Do we keep the 40 test cases?"** Keep the 40 **pairs of results** (or just the 4 counts), not the traces. The course code saves them.
- **"Do we rerun the judge 20,000 times?"** No. The judge runs on test **once**. The bootstrap only re-counts the saved results.
- **"Is 40 enough, without the pairs?"** No. Two test sets of 40 with different results give different ranges (B above). The draws are random, but they pick from **your** real results.

### 3.6 Three things to know before you trust θ

#### 3.6.1 A good judge makes θ more *certain*, not more *correct*

The correction formula removes the judge's bias even when the judge is mediocre. A weaker judge does not push θ to a wrong value. It makes θ's range **wider**. The reader (A.4): judge errors "mainly inflate uncertainty", not shift the corrected estimate. So a better judge (from more test pairs and higher TPR and TNR) gives a **narrower** range around the right value.

#### 3.6.2 How many unlabeled traces? Any number works, but few traces add noise

p_obs is itself a rate measured on a sample, the same as TPR. So it has the same problem as in section 2.3: a small sample gives a noisy rate.

| The judge says | p_obs | If you took another sample of the same size, p_obs would probably be between (95% Wilson) |
|---|---|---|
| 25 of 50 traces Pass | 0.50 | 0.37 – 0.63 |
| 500 of 1,000 traces Pass | 0.50 | 0.47 – 0.53 |

With 50 traces, p_obs itself could easily be 40% or 60%. That noise goes into θ, so θ's range gets wider (section 3.5.5, C: width 0.55 with 50 traces, 0.37 with 1,000).

**Why "about 1,000":** θ has two sources of noise, p_obs (from the unlabeled traces) and TPR and TNR (from the 40 test pairs). At about 1,000 traces, the noise from p_obs is already much smaller than the noise from the 40 test pairs. More traces after that make almost no difference (10,000 traces: width 0.36, nearly the same as with 1,000). It is a practical point for **our** test size, not a rule. With a much bigger test set, more unlabeled traces would help a bit longer.

Note: the reader's and the skill's bootstrap keep p_obs fixed, so their range does **not** show this noise. The course helper redraws the unlabeled verdicts too, so its range does.

#### 3.6.3 ⚠️ The new traces must be like the test traces (the important one)

The formula assumes that **the judge is as good on the new traces as it was on the test set**: the same TPR and TNR. That is true only if the new traces are the same kind of traffic.

**When it breaks:** the traffic changes, but your test set does not. Examples:

- Many more merchant or support users than in the test set (the judge's staff rule was tested on only 13 staff traces).
- A new feature or a new kind of question that the test set did not have.
- A new agent version whose replies have a new style (for example, a new format the judge reads in a different way).

Then the judge's **real** TPR and TNR on the new traffic may be different. The bootstrap **cannot** see this, because it only redraws the **old** test pairs. The range will still look narrow, but it can be **narrow and wrong**.

**What to do:**

1. **Spot-check from time to time.** Label a small random sample of the new traces yourself (for example 20–30), and check that the judge still agrees with you at about the old TPR and TNR.
2. **Check by group.** The course helper can compute θ for one group only (`trace_filter="role:merchant"`). If one group looks very different, check that group by hand.
3. **If agreement drops, re-validate:** label new test cases from the new traffic and measure the judge again. The skill: re-validate "when production confidence intervals widen unexpectedly".

**In one sentence:** θ's range covers the noise of a **small** test set, but not a test set that no longer **looks like** the traffic.

## 4. Summary: each step with its inputs and outputs

| Step | Inputs | Formula / method | Output | Model calls? |
|---|---|---|---|---|
| 1. Label | 100 traces | You read them | 100 labels | No |
| 2. Split | 100 labels | Stratified 20/40/40, seed 7 | train / dev / test | No |
| 3. Dev runs | Prompt + 40 dev traces | Judge → 40 verdicts; TP/FN/FP/TN | TPR, TNR + **Wilson**, per version | **Yes** (40 per version) |
| 4. Test run | Frozen prompt + 40 test traces | Same | **Honest** TPR, TNR + **Wilson** | **Yes** (40, once) |
| 5. Raw rate *(optional)* | Frozen judge + m unlabeled traces | p_obs = k / m | p_obs | **Yes** (m) |
| 6. Correct *(optional)* | p_obs + test TPR, TNR | θ = (p_obs + TNR − 1) / (TPR + TNR − 1) | θ | No |
| 7. Bootstrap *(optional)* | 40 saved test pairs + p_obs | Resample 20,000 times; 2.5% / 97.5% | θ range | No |

## 5. Three lessons from the reader (A.4)

1. The correction removes the judge's bias, even when the judge has many errors.
2. Judge errors mostly make the range **wider**. They do not move the corrected estimate.
3. A **higher TPR** narrows the range the most. In θ's formula, a small TPR is in the bottom of the fraction, so small changes in it cause big changes in θ.

## 6. What this means for our Part C and Part D

- Part C: look at TPR **and** TNR on dev for each version, with their Wilson ranges. Do not look at accuracy.
- With dev at 16 Pass / 24 Fail, any Wilson range is about ±0.15. A change from 0.81 to 0.88 between versions may be noise. Read the disagreements, not only the numbers (section 2.6).
- Use the skill's 80% / 90% as a guide, not a pass mark. The handout has no number.
- Part D: report the test confusion counts, TPR, TNR, both Wilson ranges, and the class counts. Then decide whether you would use the judge.
