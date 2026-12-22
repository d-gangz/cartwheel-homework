# Metrics by stage: corrected prevalence vs pass@k / pass^k

A concept guide for one question: the course uses two kinds of agent metrics. What does each
measure, and at which stage of the evaluation cycle do you use it?

Sources are numbered footnotes (for example [^r32]), listed at the end. *(Our reasoning)* marks
a point the course does not state.

## Start here: the three metrics

| Metric | About | Question it answers | In short |
|---|---|---|---|
| **pass@k** | **One task** | What is the chance that **at least one** of k tries passes? | **Can** it do this task? |
| **pass^k** | **One task** | What is the chance that **all** k tries pass? | Can I **rely on** it for this task? |
| **Corrected prevalence** | **Many different requests** | **How often** does this failure happen, after adjusting for the judge's errors? | **How common** is this failure? |

**Both describe the agent, but they deal with two different problems:**[^discord]

| | pass@k / pass^k | Corrected prevalence |
|---|---|---|
| What it tells you about the agent | How **reliable** the agent is on one task, over repeated runs | How **often** the agent has this failure across many unlabeled traces |
| Problem it handles | **The agent is not consistent.** The same task can pass once and fail the next time. | **The judge makes mistakes**, so its raw failure count can be too high or too low. |
| How | Repeats the same task n times | Adjusts the judge's count with TPR/TNR to estimate the agent's **true failure rate** |
| Coverage | **Deep:** one task. Says nothing about other requests. | **Wide:** a batch of different traces. Does not tell you if one task passes every time. |

- **"Reliability"** here means the results over repeated runs of one task. Both pass metrics
  measure it:[^r32] pass@k is the lenient view (at least one), pass^k is the strict view (all).
- **pass@k or pass^k?** It depends on the product, and it is your judgement call.[^discord] If one
  success is enough, use pass@k. If every try must work, use pass^k.
- **Did a prompt change work? Use both:** pass metrics on the repeatable tests show that the fix
  is **reliable**; corrected prevalence on a wider batch of traces shows that it **still
  generalizes**.[^discord]
- **How often does Eleanor check each one?**[^discord]
  - **pass@k / pass^k** (she calls it "agent reliability"): on **every change**. A bad result
    blocks the change.
  - **The judge's accuracy (TPR/TNR):** only when new traces look **meaningfully different** from
    the ones you validated the judge on.[^discord2] You do not re-align the judge for every prompt
    change.
- **The frozen judge still runs in between.** It keeps checking the agent; you only do not measure
  the **judge** again each time. But if its TPR/TNR are out of date, every corrected prevalence
  you calculate is wrong too.[^discord2] See section 4, "When to check the judge again".

**Example (pass metrics):** one task runs n = 5 times and c = 3 runs pass. For k = 3 tries:
- **pass@3 = 1.0:** only 2 runs failed, so 3 tries cannot all fail.
- **pass^3 = 0.1:** 3/5 × 2/4 × 1/3. All 3 tries pass only about 10% of the time.

**Example (corrected prevalence):** a judge checks 500 different conversations for one failure.
After the correction, the rate is 12%: about 12 in 100 conversations have this failure.

n and c are the data you collect; k is the question you ask. The results are estimates, so more
runs or more conversations give a better answer.

## 1. The short answer

You choose the metric by **the question you ask**:

- "How often does **failure mode X** happen across many different inputs?" → **corrected
  prevalence**.[^r29],[^r222]
- "How reliably does the agent handle **this specific task**?" → **pass@k / pass^k**.[^r32]

Both measure **the agent**, but different aspects of it: how common a failure is, and how reliable
the agent is on one task. So neither one replaces the other.

Corrected prevalence is the agent's **corrected failure rate**. The course reader shows the
same result from the other side, as a corrected **pass rate** (failure rate = 1 − pass rate).[^r213] Only **TPR/TNR**
measure the judge;[^oh1nov] they are an input to the correction.

## 2. The core difference: what one data point is

| | Corrected prevalence | pass@k / pass^k |
|---|---|---|
| One data point | One run of **one input** | One run of **the same task** |
| You collect | **Many different inputs, each run once** | **One fixed input, run n times** |
| Question | How often does a failure mode happen? | How reliably does this agent version succeed on this task? |
| Grouped by | Failure mode | Task (eval case) |
| Judge error | Corrected with TPR/TNR (Rogan-Gladen + bootstrap) | Not corrected; code checks or a frozen judge with measured TPR/TNR |
| Example | "About 12% of conversations have an unsupported policy claim" (made-up number) | "e-001 passed 1 of 5 baseline runs: pass@1 0.2, pass^5 0" |

Sources for the table: prevalence column[^r29],[^r222],[^r34]; pass column[^r32],[^r315],[^l6n],[^hw6].

- **pass@k needs repetition.** A production trace is a different input, run once, so n, c and
  k do not exist for it. *(Our reasoning)*
- **Prevalence needs variety.** It describes a population of inputs, not one task. *(Our
  reasoning)*
- **A link:** pass@1 = c/n.[^r32] Prevalence is the opposite side: like a one-run
  **failure** rate (1 − pass@1), but across many different inputs. *(Our reasoning)*

## 3. The two pass metrics

With n runs and c passes:[^r32],[^passk]

| Metric | Question | Formula | Use for |
|---|---|---|---|
| pass@k | What is the chance that at least one of k runs passes? | 1 − C(n−c, k) / C(n, k) | Capability: can the agent do it at all? |
| pass^k | What is the chance that all k runs pass? | C(c, k) / C(n, k) | Reliability: must work every time (refunds, permissions) |

- pass@k goes **up** as k grows; pass^k goes **down**.[^l6n]
- **n** = runs you observe (a budget choice). **k** = the question size (a product choice;
  default k = 1).[^l6n] k ≤ n.[^passk]

### Where the pass metrics fit in the full process

Antaripa's walkthrough, in short:[^sg13nov]

1. Build the agent, and try some queries end to end.
2. Make synthetic test queries (the course made 250 scenarios).
3. Run the agent and collect the traces.
4. Do error analysis to find the failure modes.
5. Choose an evaluator for each failure mode: a code check or an LLM judge.
6. Improve each judge with TPR/TNR until you trust it.
7. Improve the agent (the prompt, the tools).
8. **Test the change: pass@k and pass^k come in here.**

Her two examples:[^sg13nov]
- **pass@k (capability):** human escalation failed before, and you changed the agent. Make about 4
  different queries for it, and run each one 5 times in a separate environment. Does each query
  pass **at least once**?
- **pass^k (regression):** document citations already work. Make 3 or 4 queries for them, and run
  each one several times. Does each query pass **every time**?

### Zoom in: how to fix one failure

The 8 steps above show the whole process. Shreya's method zooms in on one failure, from step 4 to
step 8:[^oh12nov]

| Step | What you do | Example: e-006 |
|---|---|---|
| 1. **Find** | Use error analysis to find the failure mode | The agent does not check the store's own return policy |
| 2. **Make a task** | Take the user's request from the failed trace | "I have to send back the bag I got from Meridian Cycles…" |
| 3. **Reproduce** | Run the agent again. Check that it fails, **and** that the evaluator catches it | In CI, 3 of 5 runs failed, and the code check caught them |
| 4. **Change** | Change the agent | For example, improve the policy search (not done yet) |
| 5. **Measure** | Run the same task again, several times | Compare with the result before the change |

- **Do not skip step 3.** If you never see the failure **before** the fix, a pass **after** the fix
  proves nothing. *(Our reasoning)*
- **Which metric in step 5?** Start with pass@k. Use pass^k when the agent must **always** be
  correct, because it penalizes every failed run.[^oh12nov] Shreya says that you never **have to**
  use pass^k. This is not a conflict with regression tasks: those must never fail, so they are the
  case where pass^k fits (HW6 needs 5 of 5).[^hw6]
- **What score is good enough? You decide.** Shreya checks that pass@k is above a threshold. Her 70%
  is only an example, which she calls a fake number.[^oh12nov] Choose yours from how bad a failure
  is for your product.
- **Always write k with the threshold.** An agent that passes only 30% of its runs has a pass@3 of
  about 66%, but a pass@5 of about 83%. *(Our calculation: 1 − 0.7^k)*
- **In HW6,** this threshold is a **target** to work toward, not a gate: capability tasks never
  block.[^hw6]

### Which data for which metric?

| Data | What it holds | What it tests | Metric |
|---|---|---|---|
| **Labeled traces** (training, dev and test sets) | **Old** agent replies with human Pass/Fail labels | The **judge**: does it agree with you? | TPR / TNR[^r211] |
| **Unlabeled traces** | Many different conversations, each run once | The **agent**: how common is a failure? | Corrected prevalence[^r213] |
| **Eval tasks** | A user request, a starting state and a check | The **agent**: can it do this task each time? | pass@k / pass^k[^r32] |

**Can you reuse a labeled conversation as an eval task? Yes.** The reader takes tasks from failures
that you reviewed and labeled, and suggests 20 to 30 tasks.[^r312] You do not need a separate set.

**The rule:** the exact text of an eval task must not be in the **agent's prompt**, or in the
**examples of a judge**. The reader calls this prompt leakage, and suggests a CI check for it.[^r312]

| Labeled trace | Reuse it as an eval task? |
|---|---|
| Training set, used as an example in the judge's prompt | **No** |
| Training set, not used in the prompt | Allowed, but it is safer not to: you can add it to the prompt later *(our reasoning)* |
| Dev set or test set | Yes. These must never be in the judge's prompt[^r211] |

In HW6, 14 of our 15 tasks come from traces we labeled in HW4. The HW6 judge has its own,
separate labeled examples.

**Names that can confuse:**
- **Golden dataset:** the TA uses it for the labeled traces,[^sg26oct] not for the eval tasks.
- **Test set** has three meanings in the reader: the hidden labels for the judge;[^r211] all the eval
  tasks;[^r312] and the third of the eval tasks that stays hidden until the end (HW8).[^r51]
- **Eval task** is our name. The reader says "test task", "task" or "evaluation case".[^r312],[^r51]

### What is in an eval task?

| Part | Example: e-006 | Decides Pass or Fail? |
|---|---|---|
| **Input** | A shopper wants to return a bag from Meridian Cycles after 30 days | No |
| **Starting state** | The database, with the delivered order and no refund | No |
| **At least one check** (code or a judge) | The reply contains "21", and no refund was created | **Yes** |
| **Assertions** | "The deciding rule is the 21-day store window…" in plain words | No. They explain the expected behavior to a reader[^hw6] |

- **Store a check, not the old label.** The label belongs to the old reply. The agent writes a
  **new** reply in each run, so a check must grade each one. Each expected result needs a check
  that can run.[^r315]
- **Where the correct answer is:** a code check usually has it in the task ("21" for this store). A
  judge has the general rule in its prompt, and the task only names the judge. *(Our reasoning)*
- **A run passes only if all its checks pass.**
- **A code check can also be wrong.** It gives the same result each time, but "contains 21" also
  passes a reply that says "$21". Test your checks too. *(Our reasoning)*
- **Write at least one assertion.** The score does not use it, but `harbor_adapter/export.py` uses
  the first one as the task description.

### What goes into a regression task, and what into a capability task?

| | Regression task | Capability task |
|---|---|---|
| In one line | It **works now** and must not break again | The agent **cannot do it reliably yet**, or it is new |
| Put a task here when | It passes reliably, you can clearly say what a failure is, and a repeat would hurt[^l5t13],[^sg13nov] | It still fails on some or all runs, or you do not know if the agent can do it[^r314],[^sg13nov] |
| Examples | The agent uses the correct store's return window (after the fix); it never shows another shopper's order; a reply stays under a token limit[^sg10nov] | Escalation that failed before; a new tool or skill[^sg13nov] |
| Leave out | Subjective qualities such as "helpful", with no clear failure definition[^sg13nov] | Tasks that did not come from a real failure or a real new feature[^l5t13] |
| Metric and target | pass^k, close to 100%[^l6t6] | pass@k, below 100%, going up over time[^l6t6] |
| When to run | After **every** change: model, prompt, tools[^sg13nov] | When you improve that ability, or a new model comes out[^sg13nov],[^l5t13] |
| In HW6 | 5 of 5 baseline runs; any failed run blocks[^hw6] | Fewer than 5 of 5; never blocks[^hw6] |

- **A task moves from capability to regression** when it becomes reliable.[^r314],[^sg13nov]
- **Common mistakes:** no capability tasks at all;[^sg13nov] too many regression tasks;[^l5t13]
  many changes at the same time, so you cannot see which one broke the agent.[^sg13nov]

### "Deterministic": the agent, the failure definition, or the check?

The TA says to put **deterministic** behavior into regression tasks.[^sg10nov],[^sg13nov] The word
can describe three different things:

| What | Deterministic? | What it means for a regression task |
|---|---|---|
| **The agent** | Never fully. That is why we run n times.[^r32] | It does not need to be. It must be **reliable** |
| **The failure definition** | It should be **clear**: "more than 500 tokens" is clear, "not helpful" is not[^sg10nov],[^sg13nov] | This is the TA's main point |
| **The check** | Code check: yes. LLM judge: no, it can be wrong | Prefer code checks for tasks that block[^noise] |

A code check does not make the agent deterministic. Our e-006 uses only code checks: it passed 5/5
in the baseline, then 2/5 in CI, with the same agent.

**The type of task does not decide the type of check.** What you must check decides it: code for
exact facts, a judge for the meaning of the reply.[^r29],[^r315],[^hw6] Both task types can use both.
But a wrong verdict costs more in a regression task, because it **blocks** a change.

**What if a regression task needs a judge?** In this order:
1. **Try a code check first**, even for a part of the failure.[^noise]
2. **Use only a judge with a measured, very high TPR.** The Discord instructor wants a stricter bar
   for judges that block, and keeps cases with unreliable judges non-blocking.[^noise]
3. **Or lower the pass threshold**, for example 4 of 5 instead of 5 of 5.[^sg10nov]
4. **Read the trace after a Fail**, to see if the agent or the judge was wrong.[^noise]

Do not mix up points 2 and 3. Point 2 makes the bar for the **judge** higher. Point 3 makes the bar
for the **agent's runs** lower. Point 3 has a cost *(our calculation; independent runs)*:

| Chance of a pass verdict | 5 of 5 needed | 4 of 5 needed |
|---|---|---|
| A perfect agent, our judge (TPR 0.947) | 76% (24% false blocks) | 97% (3% false blocks) |
| An agent that is right only 70% of the time, perfect check | 17% | **53%** |

So 4 of 5 removes most false blocks, but it also lets more real problems through. In HW6 the rule
is fixed: a regression case needs 5 of 5.[^hw6]

**The reader does not cover this problem.** It allows frozen judges in the test set and blocks on
any regression failure,[^r314],[^r315] but it gives no adjustment for judge error in CI. Its only
"4 of 5" example is the baseline of a **capability** task.[^r33]

## 4. The stage map

The cycle: error analysis → measure → fix → PR → run all tasks → deploy → monitor → back to
error analysis.[^l6t9],[^r3intro]

| Stage | Homework | Data | Metric used to track it | Why | Sources |
|---|---|---|---|---|---|
| 1. Error analysis | HW4 | Traces a human reads | Counts per failure mode | Find **what** fails | [^r222] |
| 2. Measure | HW5 | Many unlabeled traces, once each | Judge TPR/TNR → **corrected prevalence** | Know **how often** each mode happens | [^r29],[^r222] |
| 3. Build the test set | HW6 Part A | Cases from failures, n = 5 | Pass rate → regression or capability | Fix a set of the **same** inputs | [^hw6],[^r314] |
| 4. Improve | HW8/HW9 | Dev cases (optionally a fixed input set) | See section 5 | Prove that **a change** helped | [^r51],[^hw8] |
| 5. CI gate | HW6 Parts C/D | All cases, n = 5 per PR | Regression: any failed run blocks. Capability: report pass@k | Stop a change that **breaks** something | [^hw6],[^l6t9],[^r33] |
| 6. Monitor | HW7 | A sample of production traces | Judges → **corrected failure rate over time**, plus latency, cost, tool calls | See **drift** and new failures | [^r34],[^sg20nov] |
| 7. Back to 1 | | A flagged trace, checked by a human | | It becomes a new case | [^r34],[^l6t9] |

### When to check the judge again

"Check again" means: label fresh traces by hand, and measure the judge's TPR/TNR on them.

| Check the judge's TPR/TNR again when | Example | Source |
|---|---|---|
| **The traffic changes** | New kinds of users, or new patterns of behavior | [^discord2] |
| **The product changes a lot** | New tools; changes to the backing data or the retrieval | [^discord2] |
| **People review traces again** | New human labels that you can compare with the judge | [^discord2] |
| **Some weeks have passed in production** | Label a fresh sample every few weeks | [^r34] |
| **The judge itself changes** | A new judge prompt or judge model | [judge-statistics-explained.md](../hw5/judge-statistics-explained.md) |

**You do not need it** for a normal prompt or agent change.[^discord2] If the numbers have moved,
fix the judge before you trust the corrected rate.[^r34]

**Example:** you add one sentence to the agent's prompt → keep the same judge and its TPR/TNR. You
give the agent a new returns tool, and its replies look different → label fresh traces and measure
the judge again. *(Our example)*


| Step in Improve | Metric | Sources |
|---|---|---|
| Choose what to fix | **Prevalence**: the highest-prevalence failure from the HW5 report that a dev case scores | [^hw8] |
| Decide whether a change helped | **Dev-case pass metrics** (mean case score, `write_pass_5`, cost) | [^hw8],[^r51],[^r53] |
| | **and** corrected prevalence on a wider batch of traces, to check that the fix generalizes | [^discord] |
| Confirm after deploy | **Prevalence** through monitoring | [^r34] |

**Corrected prevalence before/after a change is valid** (use confirmed by Eleanor;[^discord]
the conditions are *our reasoning*, except number 2) if you:
1. rerun the agent on **the same inputs** (for example the HW3 scenarios), not on new traffic;
2. use the same frozen judge for both. Check its TPR/TNR again only if the new replies look
   meaningfully different from the traces you validated it on (section 4);[^discord2]
3. compare the **confidence intervals**, not only the point estimates;
4. accept the cost: for example, 500 inputs = 500 agent runs + 500 judge calls per change.

| | Prevalence on a fixed input set | Dev cases with pass metrics |
|---|---|---|
| Inputs | Many (hundreds), each run once | Few (about 10 to 20). In HW8, cases that change data run 5 times and the others run once |
| Shows | The effect across a failure mode | The effect on specific tasks; reliability only for the cases that run 5 times |
| Cost per change | High | Low (HW8 allows 150 runs in total for the whole automated search) |

Related course practice: HW7 compares failure rates across two periods, with the same 50
scenarios in both;[^sg20nov],[^hw7] Glean runs
offline evals, then A/B tests.[^glean]

### How to improve the scores

The metrics only **test** the agent. To get better scores, change the **agent**. The same fixes
improve pass@k, pass^k and corrected prevalence, because all three measure the same agent. *(Our
reasoning)* A better **judge** does not make the agent better; it only makes the estimate better.

**The method:** follow the 5 steps in section 3, "Zoom in: how to fix one failure". Change one thing
at a time, then keep or revert it.[^r525]

**Use the cheapest layer that can fix the cause:**[^r524]

| Layer | Use it when | Example |
|---|---|---|
| **Prompt** | A rule is missing or unclear | Add the rule, or a few examples |
| **Tool** | Wrong tool, wrong arguments, or an unclear result | Write a clearer tool description |
| **Harness** (the code around the model) | A check is missing, or the model gets the wrong information | Block a write until the user confirms; improve the search |
| **Model** | It still fails after the other fixes | Use a stronger model, or fine-tune |

**Which fix for which score?** *(Our reasoning)*
- **Low pass@k** (it almost never works): something is probably missing, such as a rule, a tool or
  information. Add it.
- **Good pass@k, low pass^k** (it works sometimes): leave less to chance. Enforce the rule in code, or
  add a step that checks the reply.

The reader's example shows why code helps (illustrative numbers, one change after another): write
pass^5 goes from 0.60 to 0.87 with a prompt rule, then to 0.97 with a check in the tool.[^r53] The
prompt **asks** the model to follow the rule; code **enforces** it.

**Two traps** *(our reasoning)*:
- **A larger k raises pass@k, but the agent is not better.** Keep k the same when you compare.
- **A fix can work for one task only.** If you add "Meridian Cycles has a 21-day window" to the
  prompt, e-006 can pass every time, but other stores still get wrong answers. pass^k goes up, and
  corrected prevalence almost does not move. This is why you use both.

## 6. How many runs: n = 5 vs n = 50

| | n = 5 | n = 50 (or 10 to 100) |
|---|---|---|
| Job | **Decide**: the CI gate on every PR | **Measure**: a precise rate for one task |
| Why | Enough to separate 5/5 from unreliable, and cheap | A tight rate; too expensive for every PR |
| In HW6 | Baselines and CI runs | Part E's 15 runs is a small version (we skipped Part E) |

Sources: n = 5 is the reader's standard for CI, and 10 to 100 trials run outside CI;[^r32]
Shreya uses n = 50 with k = 1 or 5;[^l6n] HW6 budget.[^hw6]

Example: e-011 gave 3/5 and then 1/5 in two n = 5 jobs. That spread is normal for n = 5
(`notes/hw6/hw6-progress.md`).

## 7. Where the sources disagree

1. **Can a capability case block CI?** Reader: yes, if its rate drops below the
   baseline.[^r314],[^r33] **HW6 handout: no.**[^hw6] For the homework, the handout wins.
2. **Runs per regression case in CI.** One reader sentence says once;[^r33] elsewhere the
   reader[^r32] and the handout[^hw6] say 5 trials. The homework uses 5.
3. **LLM judges in CI.** TA: use only deterministic checks in CI.[^sg20nov] Reader and handout:
   frozen judges with measured TPR/TNR are allowed.[^r315],[^hw6] Higher rank: reader and
   handout. Both support preferring code checks for blocking.
4. **n = 5 vs n = 50.** Not a conflict: n = 5 decides, n = 50 measures (section 6).
5. **Is 1 pass of 5 good enough for a capability?** TA: yes, the capability works
   now.[^sg13nov] Reader: pass@k can mislead when the product must be reliable, for example a refund
   agent.[^r32] We read 1 of 5 as "it **can** do it", not "it is **ready**".
6. **When does a task become regression?** TA: after about 2 to 3 weeks of patterns in
   production.[^sg13nov] Reader: when it is reliable, with no time given.[^r314] HW6: 5 of 5
   baseline runs.[^hw6] Homework uses the HW6 rule; the TA's advice is for real products.
7. **n and k.** The TA runs a query 5 times and calls it pass@5.[^sg13nov] That is the simple case
   n = k. The reader keeps n and k separate,[^r32] and so do we.
8. **Must a regression task pass every run?** Lecturer: 100%; if one fails, you broke
   something.[^oh1nov18] HW6: yes, 5 of 5.[^hw6] TA: 4 of 5 is acceptable for non-deterministic
   behavior.[^sg10nov]
9. **What decides that a task is regression?** Hamel: how bad a repeat would be.[^l5t13] TA: how
   deterministic the behavior is, not only its importance.[^sg10nov] HW6: only the baseline
   result.[^hw6] Our table uses all three.

10. **When do you check the judge again?** Reader: every few weeks in production.[^r34] Eleanor: when
   you have a reason to think that it drifted.[^discord2] They fit together: use her signs as the
   trigger, and the reader's schedule to find a change that you did not notice. *(Our reasoning)*

## Open question

I asked this on the course Discord (2026-12-18). **Status: answered (2026-12-18);
the follow-up is also answered (2026-12-19), and my summary is confirmed (2026-12-20).**
- Link: https://discord.com/channels/1368666390185246770/1383192025435869236/1583472872024965264
- Thread: https://discord.com/channels/1368666390185246770/1583472872024965264

The question as posted (addressed to Hamel by @mention; verbatim):

> Hi! A conceptual question about two metrics and where each fits in the eval cycle.
>
> So far in the homework I've seen:
>
> 1. Corrected prevalence (judge + TPR/TNR + Rogan-Gladen): used in HW5 to estimate how often a failure mode happens across many unlabeled traces.
> 2. pass@k / pass^k: used in HW6 on fixed eval cases run n times, mainly for the CI gate.
>
> My current understanding:
>
> 1. pass@k / pass^k: when there are specific tasks we care about and want to know how reliably the agent handles them.
> 2. Corrected prevalence: when we want to know how the agent performs in general across many different inputs, especially unlabeled traces.
>
> Questions:
>
> 1. Is this the right way to think about the difference?
> 2. Is corrected prevalence only for the measure phase, and pass@k / pass^k only for the CI phase? Or can each one also be used in other phases (e.g. improve, monitoring)? If so, which phases, and why?
> 3. Are there cases where we should use both for the same decision (e.g. deciding whether a prompt change actually helped)?

### The answer (Eleanor, `intellectronica`, 2026-12-18; verbatim)

> That's a good way to think about it. They just deal with two different kinds of problems:
>
> * Corrected prevalence addresses judge mistakes. Because an LLM judge isn't 100% accurate, this calculation adjusts its score to give you the true failure rate across a batch of traces.
> * pass@k vs pass^k is for measuring  the agent's non-deterministic behaviour. Running the same test multiple times tells you if the agent can get it right at least once (pass@k) or every single time (pass^k), and which matters more for controlling the quality of your agent is context dependent and something you need to make a judgement call on.
>
> Using both together makes sense when deciding if a prompt change actually worked, but for these different reasons. Use pass@k / pass^k on your repeatable tests to confirm the fix is reliable, and check the adjusted judge numbers on a wider batch of traces to make sure it still generalizes.
>
> In practice, I tend to look at agent reliability much more often that I would at the judge accuracy - observing with every change and blocking on agent reliability with every change, looking at the judge when I have a significant update to the data.

**In short:** to decide if a change worked, **pass@k / pass^k** on the repeatable tests show
that the fix is **reliable** on the tasks you chose, and **corrected prevalence** on a wider
batch of traces shows that the fix **still generalizes** beyond those tasks.

### How it compares with this doc

- **Q1 (the difference): confirmed** (sections 1 and 2).
- **Q3 (both for one decision): confirmed**, with a different job for each. pass metrics on
  repeatable tests show the fix is **reliable**; corrected prevalence on a wider batch shows it
  **generalizes** (pass metrics cover only the chosen tasks).
- **Q2 (which phases): not answered directly.** Her practice: pass metrics ("agent
  reliability") on **every** change (observe and block); the judge's TPR/TNR when the **data**
  changes a lot (see the follow-up below). The reader already puts corrected prevalence in
  monitoring (section 4, stage 6).
- **New point:** which of pass@k or pass^k matters is a **judgement call** for each context.

### The follow-up question (2026-12-19, 9:53 AM; verbatim)

> @intellectronica Thanks, this is really helpful! Hmmm two quick clarifications on your last paragraph ("looking at the judge when I have a significant update to the data"):
>
> 1️⃣ Does "looking at the judge" mean:
> (a) re-validating the judge's TPR/TNR on new human labels (checks the judge)
>       OR
> (b) re-running the corrected prevalence on the data to check the true pass rate (checks the agent)?
>
> 2️⃣ And what counts as a "significant update to the data" from your experience? For example, a shift in production traffic, a new labeled dataset, or something else?

### The follow-up answer (Eleanor, `intellectronica`, 2026-12-19, 3:42 PM; verbatim)

> 1. a. It means re-validating the judge's TPR/TNR against fresh human labels (checking the judge itself). So you're still running the frozen judge on your data to check the agent, you just don't need to re-align the judge on every prompt or agent tweak. You re-check the judge's accuracy when you have reason to believe it has drifted, because if those numbers are off, any corrected prevalence estimate you calculate for the agent will be off too.
>
> 2. By significant update to the data I mean anything that makes new traces look meaningfully different from the dataset you originally validated the judge on. Some common causes are a shift in your production traffic like new kinds of users and patters of behaviour, a significant product change, like new tools or changes to backing data and retrieval, new human reviews of the traces.

**In short:** keep the judge frozen and use it to check the agent; measure the **judge** again only
when new traces look different from the ones you validated it on.

### The confirmation (2026-12-20)

My summary (9:19 AM; verbatim):

> @intellectronica Thanks, that clears it up!
>
> So: keep the judge frozen and keep using it to check the agent, and only re-validate its TPR/TNR when new traces look different from the ones it was validated on.

Eleanor (3:08 PM; verbatim):

> Yes, that's roughly the pattern I follow.

**What changed in this doc:** "Start here" (the two meanings are now one), section 4 (when to check
the judge again), section 5 (condition 2), and section 7 (item 10).

**Still not stated:** how often she runs corrected prevalence on the agent.

## Limits

- *(Our reasoning)* marks points the course does not state. Using corrected prevalence to judge a
  change is now confirmed by Eleanor;[^discord] in section 5, condition 2 comes from
  Eleanor's second answer,[^discord2] and the other three are still our reasoning. The course's HW8 method is dev cases.
- The course reader (`eval-read.pdf`) is local, not in the repo. Section numbers are stable;
  page numbers are PDF pages. It is summarized here, not quoted.
- Lecture points come from the student's notes, not from the videos.
- Handout line numbers are as of 2026-12-18 and can move.

## Sources

[^r29]: Course reader §2.9 "Implementing Metrics" (p.64): automated evaluators estimate the prevalence of each failure mode across a set of traces. Code checks are deterministic and fit objective failures; judges fit nuance.
[^r211]: Course reader §2.11 "Data Splits for Designing and Validating LLM-as-Judge" (p.67–68): training set for prompt examples, dev set to refine, hidden test set to measure; dev examples never go in the prompt.
[^r213]: Course reader §2.13 "Estimating True Success Rates with Imperfect Judges" (from p.70): use the judge's TPR/TNR to correct its raw results and estimate the true pass rate of the application.
[^r222]: Course reader §2.22 "Summary" (p.87): find failure modes, align judges with human labels, estimate prevalence with corrected confidence intervals.
[^r3intro]: Course reader, Chapter 3 introduction (p.89): CI checks before deploy; monitoring after deploy; Figure 3.1 cycle.
[^r312]: Course reader §3.1.1–3.1.2 (p.90): a test set is a collection of tasks; a task has an input, a starting state and an expected result; tasks come from labeled failures; 20 to 30 tasks; prompt leakage.
[^r314]: Course reader §3.1.4 "Two types of tasks" (p.92): regression vs capability; capability blocks only below its baseline; promote when reliable.
[^r315]: Course reader §3.1.5 "Programmatic checks and LLM judges" (p.92–93): code checks, or a frozen judge with measured TPR/TNR; Table 3.1.
[^r32]: Course reader §3.2 "Reliability under repeated runs" and §3.2.1 (p.93–95): n runs, c passes; pass@k and pass^k formulas; pass@1 = c/n; n = 5 standard in CI; 10 to 100 trials outside CI.
[^r33]: Course reader §3.3 "Running checks in CI" (p.95): CI workflow; regression task run once; capability example with a 4-of-5 baseline.
[^r34]: Course reader §3.4 "Monitoring after deployment" (p.95–97): judges on a sample of production traces, corrected with Rogan-Gladen (3.4.1); re-check judges over time (3.4.2); latency, cost, tool calls (3.4.3); back to the test set (3.4.4).
[^r51]: Course reader §5.1 (p.118–119): development and test cases; score changes with pass^k (must always succeed) or pass@k (can it do it at all).
[^r524]: Course reader §5.2.4 "Where a change belongs" (p.124, Table 5.2): prompt, tool, harness, model; choose the cheapest layer. The techniques are in §5.2.2, §5.2.3 and §5.2.6 (p.120–127).
[^r525]: Course reader §5.2.5 "A manual improvement experiment" (p.124–125): one change at a time, run the dev cases, record score and cost, keep or revert.
[^r53]: Course reader Table 5.3 (p.125): per-change dev score, dev pass rate, write pass^5, cost, keep or revert.
[^l6n]: Lecture 6 notes, topics 2 to 5 (`week-6/6. CI CD continued and retrieval.md`): N, C, k; pass@k; pass^k; Shreya uses n = 50, k = 1 or 5 (around 16:22).
[^l6t9]: Lecture 6 notes, topic 9: evals in the CI/CD loop; run all tasks on every PR; monitor with the same judges.
[^oh1nov]: Office hours notes, 1 Nov (`week-4/Office hours - 1 Nov.md`): judge metrics (TPR/TNR) vs agent metrics (pass@k).
[^oh1nov18]: Office hours notes, 1 Nov, topic 18 (around 1:34:53): regression tasks at 100%, capability tasks below 100%.
[^l5t13]: Lecture 5 notes, topic 13 (`week-5/5. CI CD for agents.md`, from 55:21): regression vs capability; seed tasks from failing traces; Hamel on too many regression tasks and catastrophic failures.
[^l6t6]: Lecture 6 notes, topic 6 (17:07): regression tasks use pass^k near 100%; capability tasks use pass@k.
[^oh12nov]: Office hours notes, 12 Nov (`week-6/Office hours - 12 Nov.md`), chapter 5 (Shreya, 25:50–27:08): make a task from the failure, reproduce it, change the system, check again; start with pass@k, and use pass^k only if the agent must always be correct; the 70% threshold is an example.
[^sg26oct]: TA study group notes, 26 Oct (`week-4/Homework study group - 26 Oct.md`), chapter 10 (50:16): the HW4 traces with failure labels are the golden dataset.
[^sg10nov]: TA study group notes, 10 Nov (`week-6/Homework study group - 10 Nov.md`), chapter 8 (45:02–47:05): deterministic behavior goes into regression; a lower threshold, such as 4 of 5, for the rest.
[^sg13nov]: TA study group notes, 13 Nov (Antaripa Saha, `week-6/Homework study group - 13 Nov.md`), chapter 2 (02:14, two groups of queries, mistakes), chapter 4 (10:02, step by step), chapter 5 (22:32, regression content), chapter 6 (26:14, capability to regression).
[^noise]: [judge-noise-in-ci.md](judge-noise-in-ci.md): section 6 (method), and the instructor's Discord answer, verbatim.
[^sg20nov]: TA study group notes, 20 Nov (`week-7/Homework study group - 20 Nov.md`): no LLM judges in CI; HW7 compares two periods and estimates failure rates.
[^discord]: Eleanor's (`intellectronica`) answer on the course Discord, 2026-12-18 (see Open question; verbatim there).
[^discord2]: Eleanor's (`intellectronica`) second answer, to the follow-up question, on the course Discord, 2026-12-19 (see Open question; verbatim there).
[^glean]: Guest lecture notes, Glean (`week-5/Guest - How to Optimize Retrieval With Evals ... (Glean).md`): offline evals first, then A/B tests.
[^hw6]: `homework/module-3/hw6.md`: line 17 (one regression + one capability), line 22 (run budget), line 93 (code checks vs accepted judge), line 95 (assertions explain; checks and judges decide), line 125 (add cases), line 135 (capability never blocks).
[^hw8]: `homework/module-5/hw8.md`: lines 17 and 19 (150-run search limit; cases that change data run five times), line 93 (choose the highest-prevalence failure), line 120 (dev runner reports mean case score, write_pass_5, cost).
[^hw7]: `homework/module-3/hw7.md`, introduction and Part A: two complete runs of the same 50 scenarios stand in for two deployment periods.
[^passk]: `tests/eval/passk.py`: function contracts (k ≤ n) and worked numbers.
