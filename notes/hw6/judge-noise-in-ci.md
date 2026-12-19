# Judge noise in CI

A concept guide for one gap: HW5 taught us to **correct** a judge's rate, but HW6 uses each
judge verdict **as it is**. This guide explains why, what the risk is, and how to control it.

## 1. The gap in one paragraph

In HW5, the judge has known errors (TPR 0.947, TNR 0.833 for `unsupported_policy_claim-v3`),
so we corrected its fail rate with Rogan-Gladen and a bootstrap. In HW6, a judge inside an eval
case gives a Pass or Fail for **one run**, and Harbor counts that verdict as the reward (1 or 0).
Nothing corrects it. So judge errors go directly into `baseline_pass_rate`, pass@k, pass^k and
the CI decision.

## 2. Two different questions

| | HW5 corrected rate | HW6 judge inside a case |
|---|---|---|
| Question | "What share of **all** traces fail?" | "Did **this run** pass?" |
| Data | Hundreds of different traces | k runs (5) of one case |
| Output | One population rate | A 1 or 0 per run |
| Can a correction help? | Yes | No: it cannot say which single verdict is wrong, and n = 5 is too small |

## 3. What each judge error does in CI

| Judge error | Measured by | In CI it causes |
|---|---|---|
| Says **Fail** on a good run (false fail) | Low **TPR** | A **false block**: the PR is blocked, but the agent did not break |
| Says **Pass** on a bad run (missed fail) | Low **TNR** | A **missed regression**: a real break goes through |

## 4. Why "very high" matters more in CI: errors compound

pass^k needs **all** k verdicts to be Pass. So the judge's errors multiply too.

With our judge (TPR 0.947) and an agent that is really correct on every run:

| k | Chance all k verdicts say Pass |
|---|---|
| 1 | 0.947 |
| 5 | 0.947⁵ ≈ **0.76** |
| 10 | 0.947¹⁰ ≈ 0.58 |

So a perfect agent fails a 5-run regression case about **1 time in 4**. A 95% judge sounds
excellent, but in pass^5 it is not "almost 100%".

## 5. What the course says

- **Lecture 5, topic 6:** aim for near-100% TPR, then maximize TNR. Benchmarks with LLM judges
  in their rubrics are "totally invalid" if TPR is not near 100%, because the task fails when
  the agent did not.
- **Lecture 5, topic 8:** a judge is a classifier, not a unit test. Accept the noise, measure it
  with TPR/TNR, and make a business decision about whether it is acceptable.
- **Lecture 5, topic 14:** make sure the judge's TPR is high before you use it in tests.
- **Lecture 6, topic 9:** look at failing traces yourself; do not trust the judge blindly.
- **HW6 handout:** code checks for exact facts; only a judge accepted in HW5; no new judge.

## 6. The method: use the verdict, do not assume it is perfect

1. **Before CI:** use only a judge with a measured, high TPR (HW5). This keeps the noise small.
2. **In CI:** count each verdict as it is. CI must decide.
3. **After a Fail:** read the critique and the trace. A wrong Fail is judge noise, not a
   regression. Do not rerun until it passes.
4. **For blocking regression cases:** prefer **code checks**. They have no judge error.
5. **Compare with the same frozen judge.** The noise is the same before and after a change, so a
   clear change in pass rate comes from the agent.

"Treat it as 100%" is the **decision rule**. "Know it is not 100%" is the **interpretation**.
You need both.

## 7. In our HW6 cases

- e-001 to e-010 use code checks → no judge noise. Good candidates for regression cases.
- e-011 to e-015 use the judge → even a perfect agent shows 5/5 only about 76% of the time.
  They will probably be **capability** cases, and their `baseline_pass_rate` includes judge error.
- Example: e-011 at 4/5 where the one Fail's critique is wrong → a judge false fail; the agent
  was 5/5.

## Open question

I asked this question on the course Discord (2026-12-18), addressed to the instructor by @mention.
**Status: answered (2026-12-19).**
The question as posted:

> Hi! I have a question about LLM judges in HW6 CI.
>
> In HW5, we use the judge's TPR/TNR to correct the aggregate pass rate for bias.
>
> In HW6, each case runs five times, and the observed pass rate determines whether it's a
> regression or capability case. For LLM-judged cases, this seems to treat the judge as 100%
> correct.
>
> From a realistic standpoint:
> 1. Should we correct the observed pass rate, or otherwise account for judge error in CI?
> 2. If so, how?

- Link: https://discord.com/channels/1368666390185246770/1552575493503717437/1583406884319273061
- Thread: https://discord.com/channels/1368666390185246770/1583406884319273061

### The answer (instructor, 2026-12-19; verbatim)

> Good question! I think we should definitely account for judge error in CI, but I wouldn’t directly apply the HW5 correction here. In HW5, we’re estimating an aggregate pass rate across a larger population of traces. With just five runs in HW6, a single misjudgment changes the pass rate by 20 percentage points, making the correction quite unstable. Also, the judge’s overall TPR/TNR might not generalize to a particular edge case.
>
> For example, even if the agent is always correct and the judge correctly recognizes a pass 95% of the time, the probability of all five runs passing is (0.95)^5 ~ approx. 77%. So there’s still a ~23% chance of CI failing purely due to judge error (assuming independent errors).
>
> In practice, I’d prefer deterministic checks wherever possible, set stricter acceptance thresholds for judges used in blocking tests, and keep cases with unreliable judges non-blocking until we have more confidence in the evaluator.

### How it compares with this doc

- **Agrees with section 6:** count verdicts as they are (no correction in CI); prefer code checks
  for blocking cases (6.4); our 0.947^5 ≈ 0.76 matches the instructor's ≈ 0.77 (section 4).
- **Agrees with section 7:** our judge cases e-011 to e-015 are capability, so they never block.
- **New points:** (a) the reason not to correct is small n plus edge cases, not only "CI must
  decide"; (b) a judge in a blocking test needs a **stricter** bar than a measurement judge.
  This doc did not say (b).

## Sources and limits

- Course notes: Lecture 5 (topics 6, 8, 14) and Lecture 6 (topic 9), read locally.
- HW6 handout: `homework/module-3/hw6.md`.
- The numbers in section 4 assume each verdict is independent and uses the HW5 test-set TPR.
  The true TPR on these specific cases is not measured.
