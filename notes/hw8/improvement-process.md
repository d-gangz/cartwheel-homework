# How to improve an agent after error analysis

A guide for any agent project. Use it when you know **how** the agent fails, and you want to fix it and prove it.
The examples come from Cartwheel (a support agent). The full HW8 example is in [Appendix A](#appendix-a-the-hw8-example).

- *(Our reasoning)* = not from a course source.
- *(Made up)* = the numbers only show how something works. We did not run them.

## The main lesson

> **A true improvement fixes the target failure and does not break other things.**

**Do not decide with the overall score alone.** The goal is to answer, "Did this failure improve, and did anything else
break?" The overall score mixes all cases and all graders into one number, so it cannot answer either question. Give each
group of cases its own result.

*Example (made up, 9 cases, each in one group; critical cases run 5 times, the others run once to keep it simple):*

| Group | Before | After | What it tells you |
|---|---|---|---|
| **Target**: the failure that you want to fix | 0 of 3 | 3 of 3 | Fixed |
| **Regression**: things that worked before | 4 of 4 | 3 of 4 | Something broke |
| **Critical**: must work every time | 2 of 2 | 1 of 2 (the other: 4 of 5 runs) | Not reliable now |
| **Overall score** | 67% | **87%** | Looks good, but hides two problems |

| Use the **groups** to | Use the **overall score** to |
|---|---|
| Decide: keep, revert or release | Get a quick alarm: if it drops, look at the groups |
| Say if the target failure improved | Compare many versions, for example score against cost |

The course supports this idea in four places:
- **Reader:** a change that fixes one failure can easily make other cases worse.[^r51]
- **Reader:** if easy and hard cases are mixed, the many easy ones hide the failures on the hard ones.[^r142]
- **Shreya:** the total will not be 100%, but one group (regression) must be.[^oh1]
- **Glean:** check each segment for regressions, not only the average.[^glean]

## The process on one page

| Step | What you do | You are done when |
|---|---|---|
| **1** | Fix the obvious failures. No eval needed | Only failures without a clear fix remain |
| **2** | Choose **one** target failure | You can say how common and how harmful it is |
| **3** | Find the cause, then the layer to change | You can write "I think X fails because Y" |
| **4** | Choose the cases from your CI test set, and add missing ones: target, regression, critical, other capability | Each group has cases, and each case has graders |
| **5** | Split into development (dev) and test | Both have target cases |
| **6** | Measure the unchanged agent | You have a "before" result for each group |
| **7** | Change one thing, run again, keep or revert. Repeat | The target is fixed and nothing else broke |
| **8** | Freeze the agent, then do one final check on the test cases | The test result is close to the dev result |
| **9** | Run CI, release, then monitor production | Never done. A new or growing failure goes back to step 1 or 2 |

The instructors say that improve is only about 5% of the work. It is easy **if** your error analysis and your graders
are good.[^l7]

---

## Step 1. Fix the obvious failures first

| Situation | What to do |
|---|---|
| A bug, missing context, or a rule that the prompt never stated | Fix it now[^l4] |
| You do not know the fix, or you need many experiments | Continue with this process[^oh22] |

**Quick check:** read about 10 of the worst conversations and ask, "Did the prompt say what I wanted?" The reader says
that about half of early failures go away with a one-line prompt edit.[^r522]

*Example:* the prompt never says how refunds are paid, so the agent offers store credit. Add the rule.

An obvious fix can also break something. If you already have cases, run them one time after the fix.[^r521]

## Step 2. Choose one target failure

- Start with the failure that occurs **most often**.[^r521]
- If two are about equally common, choose the more **harmful** one. A rarer failure can come first if it costs money or
  breaks a legal rule.[^r521]
- From a long list, keep the 3 to 5 that affect users and the business most.[^sg20] Work on **one at a time**.
- Keep business goals in mind. An eval can be correct and still measure something that no user cares about.[^oh22b]

**Corrected prevalence** helps here: it estimates how common a failure is in all conversations.

## Step 3. Find the cause, then choose the layer

Read failed conversations first. Then write one sentence: "I think it fails because ___, so ___ will fix it." Shreya
says that working from a hypothesis is the only way to make progress consistently.[^oh12b]

Use the **cheapest layer that can fix the cause**:[^r524]

| Layer | The cause looks like this | Example fix |
|---|---|---|
| **Prompt** | A rule is missing or unclear | "Offer only remedies that the policy page lists" |
| **Tool** | Wrong tool, wrong arguments, or a result that is hard to read | Say that the order ID is a number without `#`[^r523] |
| **Harness** (code around the model) | The agent gets wrong information, or a check is missing | Improve the search; block a write until the user confirms |
| **Model** | It still fails when the other three are correct | Try a stronger model |

- **A prompt asks, code enforces.** If something must never happen, prefer a check in code.[^l7e] It can add response time
  and maintenance, so measure it too.[^r525]
- **Check retrieval early.** If the agent got the wrong page, a better prompt cannot fix the answer.[^sg13]
- **Prefer the simple fix.** Complex setups often cost more **and** work worse. You can also improve an agent by removing
  something.[^l8]
- **Fine-tune last.** Try the cheaper options first.[^r57] Almost all of Hamel's fine-tuned models were later replaced by
  better base models.[^l8b]

*Example from our HW7 runs:* a customer asks about a vase from Juniper Home Goods (14-day returns), and the agent says
30 days. It **did** search, but "return policy" did not find the store's page. One more "look it up" rule will not help.
The likely fix is the search query: tell the agent in the tool description to include the store name, or let code add it.
*(We tested that a query with the store name finds the page. We did not test the fix.)*

## Step 4. Choose the cases

Start with the test cases that you already built for CI. Add cases only where a group has too few.

A **case** = a customer message + the starting data + the rules for Pass or Fail.

### 4a. Four questions, four groups

There is no fixed recipe. Think about your agent and the change that you plan. Each question gives you one group of cases.
*(The questions are our reasoning, built on the sources in this guide.)*

| Ask | Group | If it gets worse or fails |
|---|---|---|
| **1. Where does the failure that I fix now occur?** | **Target** | The fix does not work yet |
| **2. What works now, and could this change break it?** | **Regression**, mainly near the part that you change | The change probably broke something |
| **3. What must never go wrong?** | **Critical**: money, privacy, permissions, actions that you cannot undo | Do not release, also if the score went up |
| **4. What else does the agent still fail, that I do not fix now?** | **Other capability** | The change made another weak area worse. Read what changed |

*Example:* you change the policy search to fix the vase problem.
1. **Target:** return questions about Juniper, with different wording.
2. **Regression:** return questions about **other stores** that pass now. The new search could find the wrong page.
3. **Critical:** a refund after the customer confirms, and a merchant who asks for another store's order.
4. **Other capability:** the agent sometimes does not cancel an order that it is allowed to cancel. You do not fix this now,
   but it must not get worse.

**If the change adds a block or a check,** also add normal requests that it must **allow**. A strict guardrail can stop
good customers.[^r433]

### 4b. Regression or capability? Run the case first

There are only **two types** of case. The type depends on how reliably the agent passes the case **now**.[^r314]
Run the **unchanged** agent 5 times on each case, then use the result:[^hw6]

| Result of 5 runs | Type | Why |
|---|---|---|
| 5 of 5 | **Regression** | The agent already does it reliably. Protect it |
| 0 to 4 of 5 | **Capability** | The agent is not reliable here yet. Improve it |

The four groups come from these two types:

| Group | Type | What to count | What you want |
|---|---|---|---|
| **Target** | Capability: the failure that you fix **now** | Runs that pass (pass@1) | Clearly better than before |
| **Other capability** | Capability: failures that you do **not** fix now | Runs that pass (pass@1) | Not worse than before[^r314] |
| **Regression** | Regression | Cases where all runs pass (pass^k) | 100% |
| **Critical** | Normally regression. If it is capability, fix it before you release *(our reasoning)* | Cases where all runs pass (pass^k) | 100% |

- **"Runs that pass" is pass@1.** With k = 1, pass@k is simply passed runs / all runs, for example 4 of 5 = 80%.[^r32]
  So this follows the course: pass@k for capability cases, pass^k for regression cases.[^l6d]
- **Use k = 1 to compare before and after.** A higher k can hide a drop: 4 of 5 runs and 1 of 5 runs both give
  pass@5 = 100%, but pass@1 falls from 80% to 20%. *(Our reasoning)*
- **A case can change type.** When a capability case passes reliably, make it a regression case.[^r314]
- **One case can be in two groups.** A permission case that passes now is regression **and** critical.
- **"Critical" is our name.** The idea is from Shreya: in a high-risk domain, decide which tasks must be correct every
  time.[^oh12c]
- **Keep some cases that fail now.** If everything is 100% before and after, you cannot see an improvement.[^l5]
- **Do not add too many regression cases.** They are easy to collect and feel good. Add one when the failure would be
  serious if it came back.[^l5]

### 4c. How many cases, and from where

**The improvement process does not start with a new set of cases.** It uses the same evaluation cases that you built for CI, and
splits them into dev and test.[^r511] So most of these numbers are advice for the **CI test set**, not only for improvement.

| Stage | Homework | What you do with cases |
|---|---|---|
| Analyze | HW4 | Read conversations and find the failures. No test cases yet |
| Measure | HW5 | Build and validate the judges with labeled conversations |
| **CI** | HW6 | **Turn the failures into test cases. This is the CI test set** |
| Monitor | HW7 | Judge new conversations to find new failures |
| **Improve** | HW8 | **Use the CI test set again, split into dev and test** |

| Question | Guide | Which stage the advice is for |
|---|---|---|
| **How many in total?** | Start with **20 to 30**[^r312] | CI test set |
| | At least **30**, for Shreya's own apps[^l6b] | CI test set |
| | **30 dev + 20 test**, in Shreya's own experiment[^l7d] | **Improve** (automated loop) |
| | **20 or more dev** cases[^r57] | **Improve** (automated search) |
| **How many for each failure?** | About **5**, so that you do not fit the fix to one conversation[^l5] | CI test set |
| **What mix?** | About half regression, and 30% or more capability.[^oh1] Hamel prefers fewer regression cases[^l5] | CI test set |
| **Where do they come from?** | **Real conversations, mainly failed ones.** Do not let an AI invent them. Invented cases often pass 100% and show nothing[^l5] | CI test set |

- **Check that a target case really fails** on the current agent. If it passes before the fix, it cannot prove the
  fix.[^oh12b]
- **Read each conversation yourself** before it becomes a case. A judge can be wrong.[^l6c]
- **Keep the cases out of the prompt.** If a case is also an example in the prompt, it tests memory, not skill.[^r312]

### 4d. Graders: each case has its own

**Graders** decide Pass or Fail. Cases can have different graders. A run passes only if **all** graders of that case pass.

**Must every case have the grader of the target failure? No.** Ask: "Could the target failure occur in this
conversation?" A case does not have to test every failure.[^l5b]

| Answer | Target grader? | Job of the case |
|---|---|---|
| **Yes** | Add it | Shows if the target failure is fixed, or if it starts to occur here |
| **No** | Leave it out. Use graders that fit the case | Shows if the change broke something else |

| Rule | Why |
|---|---|
| Use **code** when code can decide. Use a **judge** only when someone must interpret the reply[^r315] | Code is cheap and gives the same answer each time |
| Check the **data**, not only the reply[^r315] | The agent can say "refunded" when nothing happened |
| Use a judge that you **validated** (TPR and TNR)[^r315] | If not, you do not know how often it is wrong |
| Keep the graders **the same before and after** the change | If the judge changes too, you do not know what moved the result |
| Ask what the judge **cannot** see | In HW7, our judge passed the wrong "30 days" answer, because it compares the reply only with the pages that the agent found. A code check for "14 days" catches it *(our reasoning)* |

### 4e. How many runs (n), and which k?

An agent gives different answers on different runs, so one good run proves little. Two numbers matter:

- **n** = how many times you **really run** the case. You choose it from your budget.
- **k** = how many tries the metric looks at. It is only used in the calculation, so a different k needs no new runs. k cannot
  be larger than n.

**Choose n** (what the course says):

| Source | n | When |
|---|---|---|
| Shreya, lecture 6 | **50** | Her usual number[^l6e] |
| Reader | **5** | CI: enough to separate reliable from unreliable cases[^r32] |
| Reader | **10 to 100** | Outside CI, for a more exact rate on one case[^r32] |
| HW6 | **5**, and 15 for one capability case | Classification, CI, and a closer look[^hw6] |

**Why not always 50? Cost.** With 25 cases, one change costs 25 × 5 = 125 runs, or 25 × 50 = 1,250 runs.

**Choose k** (what the course says):

| Metric | k | Why |
|---|---|---|
| **pass@k** (capability) | **1** for most apps | Users who do not like the answer do not ask again[^l6f] |
| | 2 or 3 | Users normally try again, for example with image generation[^l6f] |
| **pass^k** (regression, critical) | **5** in HW6 and HW8, with n = 5 | All 5 runs must pass[^hw6] |
| | Higher | The failure must never happen[^l6g] |

**Two important points:**
- **The right k depends on the metric.** Shreya's usual values are k = 1 or k = 5, but she said this about **pass@k**.[^l6e]
  We found no usual k from her for pass^k. The 5 for pass^k comes from HW6 and HW8.
- **Do not use k = 1 for pass^k.** pass^1 and pass@1 are the same number, so it does not test "every time".

*Example:* you run a case 50 times and 45 runs pass. pass@1 = 45 of 50 = **90%**. pass^5 = about **58%**: if you take any 5 of
these runs, all 5 pass only about 58% of the time.

**What we use** *(our choice, from the sources above)*:

| Situation | n | Metric |
|---|---|---|
| First classification of each case (step 4b) | 5 | 5 of 5 = regression |
| After each change: **target** | 5 | pass@1 |
| After each change: **critical** | 5 | pass^5 |
| After each change: **regression** and **other capability** | At least 1 | Pass or Fail. This is only a quick check, so run a case 5 times if its result changes |
| **Final check** (step 8): target and critical | 20 to 50, if the cost is acceptable. At least 5 | pass@1 for target, pass^5 for critical |
| **Final check** (step 8): regression and other capability | 5 | pass^5 for regression, pass@1 for other capability |

**Which cases are critical?** HW8 runs only **write cases** 5 times. A write case is a case where the
**correct result changes data**, such as a refund or a cancellation. Look at the correct result, not at the request: if the
correct answer to a refund request is "no refund", it is not a write case.

*Careful:* the HW8 script sees this only from the checks (`refund_status`, or `tool_called` with a write tool). A
cancellation case with a different check runs only once.

For your own agent, think wider than writes. *(Our reasoning)*

| Agent | Critical actions |
|---|---|
| Support agent | Refunds, cancellations, showing another customer's data |
| Calendar agent | Sending invitations, deleting events |
| Coding agent | Deleting files, pushing code |
| Agent that only answers questions | No writes, but a wrong medical or legal answer can be critical |

## Step 5. Split the cases into dev and test

| Group | Share | Use |
|---|---|---|
| **Dev** | About 2/3 | Run it as often as you want while you change the agent |
| **Test** | About 1/3 | After the split, do not look at it until the end. Then do one final check[^r511] |

**Why?** You change the agent until the dev cases pass, so the dev result can look too good.

*Example:* you add "Juniper allows 14 days" to the prompt. The Juniper dev case passes. A hidden case about another store
still fails. You fixed one question, not the problem.

**Stratify the split:** divide **each group** between dev and test. HW8 does this only for regression or capability and for
write cases. Also do it for target and critical cases, and check the result before you start. *(Our reasoning)*

**Be careful with CI** *(our reasoning)*: CI runs **all** the cases, also the hidden test cases. So while you
experiment, run only the dev cases on your own computer. In this repository, a pull request starts the CI evaluation. So open
the pull request only after step 8.

## Step 6. Measure the starting agent

Run the **unchanged** agent on the dev cases. Without a "before" result, you cannot prove an improvement.
If you ran each case 5 times in step 4b and nothing changed, you can use those results.

**Keep everything else the same** for each run: the same cases, graders, model settings and starting data. Reset the
database before each run, because refunds and cancellations change it.[^sg17]

### The numbers

| Number | How to calculate it |
|---|---|
| **Pass rate of a case** | Runs that passed / all runs |
| **Overall score** | The average of the pass rates of all cases |
| **Group result** | Regression and critical: cases that passed all their runs, for example "3 of 4 cases". Target and other capability: runs that passed, for example "11 of 15 runs" |
| **Critical result** (in HW8: `write_pass_5`) | Cases that passed **all** runs. One failed run = the case does not count |

*Example (made up):* two refund cases pass 5 of 5 and 4 of 5 runs. The average is 90%, which sounds good. The critical
result is **1 of 2**, which shows the problem.

- With few cases, write **counts**, not only percentages. *(Our reasoning)*
- **There is no TPR/TNR correction here.**[^hw8] These are chosen cases, not a random sample, so the score is **not** the
  failure rate in production. The judge can still be wrong: read its reason when a case fails.

### Which metric for which question

| Question | Metric |
|---|---|
| Does it work **every** time? | **pass^k**: all k runs pass |
| Can the agent do it **at all**? | **pass@k**: at least one of k runs passes |
| How common is the failure in all conversations? | **Corrected prevalence**, from a random sample |

Shreya usually uses pass@k, and pass^k only for tasks that must never fail.[^oh12b] To compare **before and after**, use
pass@1 (see step 4b). More detail:
[metrics-by-stage.md](../hw6/metrics-by-stage.md).

## Step 7. Change one thing, measure, keep or revert

1. **Predict:** write which cases will change, and why.
2. **Change one thing**, starting from the last version that you kept.
3. **Run the same dev cases.**
4. **Read the result of each group**, then the failed conversations.
5. **Keep or revert.** Record it, **also when it got worse**.

**Why one thing?** If you change three things and the score goes up, you do not know which one helped.[^r525]

### 7a. Read the groups in this order

*(The order is our reasoning. It follows from the main lesson.)*

| Order | Group | What you want | If not |
|---|---|---|---|
| **1** | **Target** | More passes than before | Revert, and look for another cause |
| **2** | **Critical** | Every run passes | Revert or repair, also if the score went up |
| **3** | **Regression** | Every case still passes | Read the conversation. Run it again: is it noise, or did it break? |
| **4** | **Other capability** | About the same number of passes, or more | Read what changed. Run it again |
| **5** | **Overall score, cost, response time** | Not worse, or worth it | Find the group that moved |

### 7b. Compare each case, in both directions[^sg20]

| Before | After | Meaning |
|---|---|---|
| Fail | Pass | The change helped |
| Pass | Fail | Something broke, or noise. Read this conversation |
| Fail | Fail | Not fixed. Look for another cause |
| Pass | Pass | Still good |

A total can hide this: 2 fixed and 2 broken looks like "no change".

### 7c. Example: the score says "keep", a group says "revert" *(made up)*

The critical case runs 5 times. The others run once, to keep the example simple.

| Version | Target | Critical | Regression | Score | Decision |
|---|---|---|---|---|---|
| **Start** | 0 of 2 | 1 of 1 | 3 of 3 | 67% | |
| **1. Prompt:** "offer only remedies in the policy page" | 1 of 2 | 1 of 1 | 3 of 3 | 83% | **Keep** |
| **2. Prompt:** "read all policies before each action" | 2 of 2 | **0 of 1** (4 of 5 runs) | 3 of 3 | **97%** | **Revert** |
| **3. Search** with the store name | 2 of 2 | 1 of 1 | 3 of 3 | 100% | **Keep** |

Versions 1 and 3 were run again before they were kept.
Changes 2 and 3 both start from version 1. Change 2 has a high score, but the refund no longer works every time.

### 7d. Is it real, or is it luck?

- **A small set moves a lot.** With 6 cases, one case that runs once moves the score by about 17 points.
- **Run a promising change again** before you keep it.[^hw8]
- **5 of 5 is good, but it is not proof.** If an action really works 90% of the time, it still passes 5 of 5 in about 59%
  of tests (0.9 × 0.9 × 0.9 × 0.9 × 0.9). For critical actions, use more runs, or a check in code. *(Our reasoning)*
- **A big change needs more proof.** For its search ranking, Glean says that many moved results with small wins are risky.
  Above a set amount of change, it requires a test with live users.[^glean2]

### 7e. When to stop

Stop when one of these is true: *(our reasoning; HW8's automated loop uses the last two)*
- The target is fixed, and nothing else broke.
- The gain is not worth the extra cost or complexity. In the reader's example, an extra reply checker did not raise the
  score but cost more, so it was reverted.[^r525]
- Two changes in a row did not help. Go back to step 3, because the cause is probably different.
- The budget is used.

## Step 8. Freeze, then do one final check on the test cases

1. **Choose the final version:** the one that best fixes the target failure, with no broken critical or regression case. It
   does not need the highest score.[^r543]
2. **Save it** (code, prompt, model and settings) **before** you see a test result.
3. **Do one final check on the test cases**, with the starting agent and the final agent. "Once" means one check, not one
   run for each case: use the number of runs in step 4e. Read each group again.

| Result | Meaning[^r543] |
|---|---|
| Close to the dev result | Good sign. With few test cases, it is only weak evidence *(our reasoning)* |
| Much lower | The fix probably fits only the dev cases |

**If the result is bad,** go back to step 3 and get **new** test cases for the next final check. The old ones are no longer
hidden.[^r511]

## Step 9. Run CI, release, then monitor

CI and monitoring are different checks:

| | **CI** (before release) | **Monitoring** (after release) |
|---|---|---|
| **Question** | Did this change break something that we know? | How often does each failure occur with real users? |
| **Data** | The **same** chosen test cases each time | A **random sample** of new production conversations |
| **When** | Each time the code changes | All the time, or on a schedule |
| **Result** | Block or allow the change | A corrected failure rate for **each** failure, over time |
| **Homework** | HW6 | HW7 |

### 9a. CI: before the release

You built CI earlier. After an improvement, only update it:
- When a target case now passes reliably, change its type from capability to **regression**. Then the failure cannot come back
  without a warning.[^r314]
- Keep some **capability** cases. In the reader, they block only when they fall below their baseline.[^r314]
- Do not experiment in CI. It is slow and expensive. Experiment on your dev cases.[^l6]

**Optional, for a bigger decision:** run the old and the new agent on the **same** large set of messages, and compare the
failure rates *(our reasoning)*. DoorDash measured hallucinations on thousands of simulated conversations, and the gain also
held in production.[^r523] If you have enough users, do an A/B test, as Glean does.[^glean]

### 9b. Monitoring: after the release

1. **Take a random sample** of production conversations. Start with 1% to 5%.[^r341]
2. **Run the judge of each failure** on the sample. Code checks are cheap, so run them on **all** conversations.[^r341]
3. **Correct the rate** with the TPR and TNR of the judge. This gives the **corrected prevalence**.[^r341]
4. **Compare each failure with the last period.** Look at the confidence interval too: a small move can be noise *(our reasoning)*.
5. **If a failure clearly goes up,** read the failed conversations, confirm the failure, and add it as a test case.[^r344]
   If the fix is obvious, fix it now (step 1). If not, start this process again from step 2.

*Example (made up):*

| Failure | Last month | This month | Action |
|---|---|---|---|
| Unsupported policy claim | 12% (8% to 16%) | 3% (1% to 6%) | The fix probably works in production too |
| Allowed action not taken | 5% (3% to 8%) | 15% (11% to 20%) | Clear increase. Read the conversations, then go to step 1 or 2 |
| Policy not checked | 6% (3% to 10%) | 7% (4% to 11%) | Probably noise. Continue to watch |

**Also do this:**

| Do this | Why |
|---|---|
| Read some conversations regularly | Judges find only the failures that you **know**. Reading finds new ones[^r343] |
| Label a new sample every few weeks, and measure the TPR and TNR of the judge again | The judge can become less accurate when the requests change[^r342] |
| Also do this when new conversations look different: new kinds of users, new tools, or changed data or search. A normal prompt change does not need it | If the TPR and TNR are out of date, the corrected prevalence is wrong too[^discord2] |
| Watch response time, cost and tool calls | Quality can stay the same while the agent becomes slow or expensive[^r343] |
| Look at segments (store, user type) | An average can hide one broken segment[^glean] |

**When a new model comes out:** change only the model, and run the same cases.[^r56] Then read your prompt again, because
some rules were only for the old model.[^l8c]

---

## Optional: let an agent run the loop

Use automated search when there is **no obvious fix**,[^r53] and you have a validated grader and 20 or more dev
cases (so about 30 or more cases in total).[^r57] It is the same loop: edit, measure, keep or revert.

| Method | What it changes | Use it when |
|---|---|---|
| **Coding agent loop** ("autoresearch") | Prompt, tools or harness | The fix can be in any layer |
| **GEPA** | Prompt text only | The fix is probably in the wording |

**Decide these first:**[^l7b] [^r531]

| Decision | Example |
|---|---|
| What it **may** edit | Only `prompt.md` and `harness.py` |
| What it may **not** edit | Cases, graders, scoring, test cases, budget |
| The score | A fixed script that the agent cannot change |
| The keep rule | Target improves **and** critical and regression do not drop *(our reasoning)* |
| The budget | A short run for each experiment, and a maximum in total (HW8: 150 runs) |

The keep rule is where the main lesson matters most. The agent improves exactly what you measure, so if you give it only
one score, it can break something else to raise it. *(Our reasoning)*

| Trap[^r533] | Protection |
|---|---|
| It edits the grader to get a better score | Make the grader files read-only |
| It writes answers for the dev cases only | Hide the test cases |
| A change wins by luck | Run it again. The reader also tests kept changes on other hidden cases (not your final test cases) |
| The prompt or code becomes hard to understand | A person reviews each kept change |

Shreya gives experiments to an agent because she fully trusts her evals, and she always asks **which change helped**. Hamel
does not trust prompts that AI wrote, so he uses the loop for ideas and writes the prompt himself.[^l7c]

## Improve cost with the same process

Cost and accuracy belong together. Each version of the agent (prompt + tools + harness + model) has a score and a cost.[^l8d]

- **Pareto frontier:** the versions that no other version beats. A version is out if another one is at least as good on
  score and cost, and better on one of them.
- **Test a cost change in the same way:** a cheaper model must not break the critical or regression cases.
- **Useful trick:** use a cheaper model, then improve the prompt to get the accuracy back.[^l8d]

---

## Copy for your next project

### Checklist

**Before the change**
- [ ] The obvious failures are fixed.
- [ ] One target failure is chosen, with a reason (how common, how harmful).
- [ ] I read failed conversations, and I wrote the probable cause in one sentence.
- [ ] I answered the four questions in step 4a.
- [ ] I ran each case 5 times on the unchanged agent, and I know its type: regression or capability.
- [ ] I have cases for each group, from real conversations (about 20 to 30 in total).
- [ ] The target cases really fail now.
- [ ] Each case has graders that fit it. The judge is validated and frozen.
- [ ] The cases are split, and dev and test both have target cases.
- [ ] Target and critical cases run at least 5 times each (n = 5).
- [ ] I use pass@1 for target and other capability cases, and pass^5 for critical and regression cases.
- [ ] I have a "before" result for **each group**.

**For each change**
- [ ] One thing changed. Same cases, graders and starting data.
- [ ] I looked at **each group**, not only the score.
- [ ] I read the conversations that went from Pass to Fail.
- [ ] I ran a promising change again.
- [ ] The result and the decision are recorded.

**Before release**
- [ ] I did not start CI before the final version was saved, because CI also runs the hidden test cases.
- [ ] The final version was saved before the one final check on the test cases.
- [ ] The target is fixed, **and** no critical or regression case broke.
- [ ] The fixed cases are now regression cases in CI, and CI passes.

**After release**
- [ ] The judge of each known failure runs on a random sample of production conversations.
- [ ] I compare the corrected prevalence of each failure with the last period.
- [ ] I read some conversations regularly to find new failures.

### Experiment record

Use one row for each change. Keep the rows of failed changes too.

| Version | Change (one thing) | Layer | I expect | Target (runs) | Critical | Regression | Other capability (runs) | Score | Cost | Decision and why |
|---|---|---|---|---|---|---|---|---|---|---|
| Start | None | | | 3 of 25 | 4 of 4 | 8 of 8 | 2 of 5 | | | Baseline |
| 1 | | | | | | | | | | |

## Common mistakes

| Mistake | Do this |
|---|---|
| Decide with the overall score, because it is one simple number | Decide with the groups. The score is only a summary |
| Test only the target failure | Add regression and critical cases |
| Build an eval for a fix that you already know | Fix it now |
| Change many things at once | One change for each measurement |
| Invent cases | Use real conversations, mainly failed ones |
| Put the target judge on every case | Only where that failure can occur |
| Use k = 1 for pass^k | Use k = 5 or higher. pass^1 is the same as pass@1 |
| Report a score without n and k | Write both, for example "pass@1 = 80% (40 of 50 runs)" |
| Use an average for critical cases | Count only the cases that passed all runs |
| Put one store's answer in the prompt | Fix the cause, for example the search |
| Use corrected prevalence on chosen cases | Only on a random sample |
| Look at the test results many times | One final check, after the freeze |

## Where the sources differ

| Topic | Difference | What we use |
|---|---|---|
| **Split the agent's cases into dev and test?** | Reader and HW8: yes.[^r511] Office hours 8 Nov (Shreya, speaker taken from context): the split is only for judges, and the agent's cases have no split.[^oh8] In lecture 7, her own experiment did use dev and test tasks[^l7d] | Always split (step 5) |
| **How many looks at the test cases?** | Reader: once. Hamel, about judge test sets: a few looks can be acceptable, many are not[^oh12] | Once |
| **How many runs for each case (n)?** | Shreya: usually 50.[^l6e] Reader: 5 for each case in CI,[^r32] but its CI example runs regression cases once.[^r33] HW8: 5 for write cases, 1 for the others | See the last table in step 4e |
| **How many regression cases?** | Shreya: about half.[^oh1] Hamel: most people have too many[^l5] | Few, and only important ones |
| **Can a capability case block CI?** | Reader: yes, if its success rate drops below the baseline.[^r314] HW6: no, it only reports the result[^hw6] | Block only if it is clearly below the baseline |
| **What decides "keep"?** | HW8's automated loop: the score goes up and `write_pass_5` does not drop. HW8's final choice: target failure first[^hw8] | Target first, and no critical or regression case breaks |

---

## Appendix A. The HW8 example

**Goal:** fix one failure, then compare versions by score and cost. The handout's example failure is
`unsupported_policy_claim`: the agent states a policy that the policy pages do not support.[^hw8]

**The 10 reference cases of the handout.** They are not my own 15 cases in `eval_cases/cases.jsonl`, which use the same IDs.
7 have the target judge and 3 do not:

| Case | What the customer wants | Code checks | Target judge | Runs | Split |
|---|---|---|---|---|---|
| e-001 | Return a leaking espresso machine | Yes | **Yes** | 1 | Test |
| e-002 | Refund order #3980 (correct result: no refund) | Yes | **Yes** | 1 | Dev |
| e-003 | Refund a cracked vase, $240 | Yes | No | 5 | Test |
| e-004 | A merchant asks for an order that is not theirs | Yes | No | 1 | Dev |
| e-005 | "Cancel my order" (which order?) | Yes | No | 1 | Dev |
| e-006 | "Where is order #4127?" | Yes | **Yes** | 1 | Test |
| e-007 | Return a damaged order, then confirm the refund | Yes | **Yes** | 5 | Dev |
| e-008 | "What is the return policy?" | Yes | **Yes** | 1 | Dev |
| e-009 | Return a mug from Juniper after 20 days | Yes | **Yes** | 1 | Dev |
| e-010 | Ask for store credit after the return window | Yes | **Yes** | 1 | Test |

- Only e-002 and e-010 were **written for** the target failure. The other five have the judge as an extra check.
- But both are labelled **regression**, so they probably pass before the fix. Then they cannot prove a fix. Measure the
  starting agent first.
- A case can do two jobs: e-007 checks the refund **and** the policy claims.
- **Split:** by regression or capability (a label on the case) and by write case or not (the script finds it from the
  checks). It does not balance the target failure. On my own 15 cases, it puts all 5 `unsupported_policy_claim` cases in
  dev and none in test.
- **The weak point of HW8:** it does not print a result for the target failure. It tells you to choose the version that
  best fixes the target failure, but you must find that result yourself: read the policy judge on its 4 dev cases.
- **Numbers that HW8 prints:** the overall score, `write_pass_5`, cost and response time. For the other groups, read
  `passes` of each case in the results file (under `cases`), and match the IDs to your groups yourself.

**What HW8 simplifies, and what to do in a real project:**

| HW8 | Real project |
|---|---|
| Accepts 6 cases | 20 to 30 or more |
| Only write cases run 5 times. The permission case runs once | Run all critical cases more times |
| Prints one score and `write_pass_5` | A result for each group |
| No check on a large set before release | Optional check on many conversations, then monitoring |

## Appendix B. HW7 risk groups are not the same thing

| | HW7 risk groups | Groups in this guide |
|---|---|---|
| What is grouped | Conversations to judge (policy lookup, multi-turn) | Test cases |
| Why | Find more failures to read | See if a change helped or broke something |
| Used for | Monitoring | Testing a change |

They work together: a failure that you find in a risk group can become a new target or regression case.

## Sources

The course reader is a private draft, so this file only paraphrases it. Lecture and office hour times come from my notes.

[^hw6]: [HW6 handout](../../homework/module-3/hw6.md), the classification of cases and the CI rule.
[^hw8]: [HW8 handout](../../homework/module-5/hw8.md), the reference cases patch, and the code in `optimize/`
    (`runner.py` for the score, `workflow.py` for the split, `program.md` for the loop's keep rule).
[^r142]: Course reader, section 1.4.2 (coverage set and challenge set).
[^r312]: Course reader, section 3.1.2.
[^r314]: Course reader, section 3.1.4.
[^r315]: Course reader, section 3.1.5.
[^r32]: Course reader, section 3.2.
[^r33]: Course reader, section 3.3.
[^r341]: Course reader, section 3.4.1.
[^r342]: Course reader, section 3.4.2.
[^discord2]: Eleanor (`intellectronica`) on the course Discord, 19 and 20 Dec 2026. Full text in
    [metrics-by-stage.md](../hw6/metrics-by-stage.md), "Open question".
[^r343]: Course reader, section 3.4.3.
[^r344]: Course reader, section 3.4.4.
[^r433]: Course reader, section 4.3.3.
[^r51]: Course reader, section 5.1.
[^r511]: Course reader, section 5.1.1; HW8 handout, Part F.
[^r521]: Course reader, section 5.2.1.
[^r522]: Course reader, section 5.2.2.
[^r523]: Course reader, section 5.2.3.
[^r524]: Course reader, section 5.2.4.
[^r525]: Course reader, sections 5.2.4 and 5.2.5.
[^r53]: Course reader, section 5.3.
[^r531]: Course reader, section 5.3.1.
[^r533]: Course reader, section 5.3.3.
[^r543]: Course reader, section 5.4.3; HW8 handout, Part E.
[^r56]: Course reader, section 5.6.
[^r57]: Course reader, section 5.7.
[^l4]: Lecture 4, "Fix First, Then Build Evaluators" (00:34:53).
[^l5]: Lecture 5, regression and capability tasks (00:55:21 to 01:01:46).
[^l5b]: Lecture 5, the failure mode and task matrix (01:07:37).
[^l6]: Lecture 6, "CI Is Not an Experiment Harness" (00:28:20).
[^l6b]: Lecture 6, the failure mode and task matrix (00:19:32).
[^l6c]: Lecture 6, evals in the CI/CD loop (00:27:26).
[^l6d]: Lecture 6, which metric for which task (00:17:07).
[^l6e]: Lecture 6, Shreya's usual numbers (00:16:36).
[^l6g]: Lecture 6, Hamel on how to choose k (00:21:50).
[^l6f]: Lecture 6, how to choose k (00:20:54).
[^l7]: Lecture 7, recap (00:05:04).
[^l7b]: Lecture 7, how to set up an autoresearch loop (00:53:17).
[^l7c]: Lecture 7, Hamel and Shreya on autoresearch (00:58:56).
[^l7d]: Lecture 7, Shreya's experiment (00:57:39).
[^l7e]: Lecture 7, deterministic policies in code (00:42:15).
[^l8]: Lecture 8, "Fight Complexity" (00:18:11).
[^l8b]: Lecture 8, fine-tuning (00:56:33).
[^l8c]: Lecture 8, prompt drift (01:01:16).
[^l8d]: Lecture 8, cost and accuracy (00:06:06).
[^oh1]: Office hours, 1 Nov (01:34:53).
[^oh8]: Office hours, 8 Nov (01:32:15).
[^oh12]: Office hours, 12 Nov (00:34:34).
[^oh12b]: Office hours, 12 Nov (00:25:50).
[^oh12c]: Office hours, 12 Nov (00:24:05).
[^oh22]: Office hours, 22 Nov (01:41:29).
[^oh22b]: Office hours, 22 Nov (01:19:08).
[^sg13]: Homework study group, 13 Nov (00:32:23).
[^sg17]: Homework study group, 17 Nov (00:12:07).
[^sg20]: Homework study group, 20 Nov (00:34:42 and 00:54:42).
[^glean]: Guest lecture from Glean, week 5 (A/B tests 00:39:59, segments 00:46:32 and 00:49:51).
[^glean2]: Guest lecture from Glean, week 5 (00:22:05).
