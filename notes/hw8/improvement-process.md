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

*Example (made up, 9 cases, each in one group):*

| Group | Before | After | What it tells you |
|---|---|---|---|
| **Target**: the failure that you want to fix | 0 of 3 | 3 of 3 | Fixed |
| **Regression**: things that worked before | 4 of 4 | 3 of 4 | Something broke |
| **Critical**: must work every time (5 runs each) | 2 of 2 | 1 of 2 (the other: 4 of 5 runs) | Not reliable now |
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
| **4** | Build the cases: target, regression, critical | Each group has cases, and each case has graders |
| **5** | Split into development (dev) and test | Both have target cases |
| **6** | Measure the unchanged agent | You have a "before" result for each group |
| **7** | Change one thing, run again, keep or revert. Repeat | The target is fixed and nothing else broke |
| **8** | Freeze the agent, then run the test cases once | The test result is close to the dev result |
| **9** | Release, monitor, add new failures | Never done. Go back to step 1 |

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

## Step 4. Build the cases

A **case** = a customer message + the starting data + the rules for Pass or Fail.

### 4a. Think: what must this test show?

There is no fixed recipe. Think about your agent and the change that you plan. Ask these four questions:
*(our reasoning, built on the sources in this guide)*

| Ask | Add these cases | A failure here means |
|---|---|---|
| **1. Where does the target failure occur?** | **Target** (the main group) | The fix does not work yet |
| **2. What works now, and could this change break it?** | **Regression**, mainly near the part that you change | The change probably broke something |
| **3. What must never go wrong?** | **Critical**: money, privacy, permissions, actions that you cannot undo | Do not release, also if the score went up |
| **4. What can these cases not show?** | None | Check more conversations, or monitor after release |

*Example:* you change the policy search to fix the vase problem.
1. **Target:** return questions about Juniper, with different wording.
2. **Regression:** return questions about **other stores** that pass now. The new search could find the wrong page.
3. **Critical:** a refund after the customer confirms, and a merchant who asks for another store's order.
4. **Not shown:** stores and questions that are not in your cases.

**If the change adds a block or a check,** also add normal requests that it must **allow**. A strict guardrail can stop
good customers.[^r433]

### 4b. The groups

| Group | Meaning | Metric | Target |
|---|---|---|---|
| **Target** | The failure that you fix now | Cases or runs that pass | Clearly better than before |
| **Regression** | Works now, and must continue to work | pass^k: all runs pass | 100% |
| **Critical** | Must work every time | pass^k, with more runs *(our reasoning)* | 100% |
| **Other capability cases** | Other failures that are not fixed yet | Pass rate | Not worse than before[^r314] |

- **Why not pass@k here?** It can hide a drop: from 5 of 5 runs to 1 of 5 runs is still "pass". Use it only to see if the
  agent can do the task at all. *(Our reasoning)*
- **Target cases are normally capability cases**: the agent passes them only sometimes, or never. When they pass reliably,
  some of them become regression cases.[^r314]
- **One case can be in two groups.** A permission case that passes now is regression **and** critical.
- **"Critical" is our name.** The idea is from Shreya: in a high-risk domain, decide which tasks must be correct every
  time.[^oh12c]
- **Keep some cases that fail now.** If everything is 100% before and after, you cannot see an improvement.[^l5]
- **Do not add too many regression cases.** They are easy to collect and feel good. Add one when the failure would be
  serious if it came back.[^l5]

### 4c. How many cases, and from where

| Question | Guide |
|---|---|
| How many in total? | Start with **20 to 30**.[^r312] Shreya has at least 30 for her own apps[^l6b] |
| How many for each failure? | About **5**, so that you do not fit the fix to one conversation[^l5] |
| What mix? | Shreya: about half regression, and 30% or more capability.[^oh1] Choose regression cases with care |
| Where do they come from? | **Real conversations, mainly failed ones.** For regression, use failures that you already fixed. Do not let an AI invent cases. Invented cases often pass 100% and show nothing[^l5] |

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

### 4e. Which cases need more runs?

An agent gives different answers on different runs, so one good run proves little. Run the important cases more times:

| Cases | Runs, before and after the change *(our choice)* |
|---|---|
| **Target** and **critical** | 5 for each case |
| **All others** | At least 1. Run the case again if its result changes |

HW8 does this for **write cases**. A write case is a case where the **correct result changes data**, such as a refund or a
cancellation. Look at the correct result, not at the request: if the correct answer to a refund request is "no refund", it
is not a write case.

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
| **Test** | About 1/3 | Do not look at it until the end. Run it once[^r511] |

**Why?** You change the agent until the dev cases pass, so the dev result can look too good.

*Example:* you add "Juniper allows 14 days" to the prompt. The Juniper dev case passes. A hidden case about another store
still fails. You fixed one question, not the problem.

**Stratify the split:** divide **each group** between dev and test. HW8 does this only for regression or capability and for
write cases. Also do it for target and critical cases, and check the result before you start. *(Our reasoning)*

## Step 6. Measure the starting agent

Run the **unchanged** agent on the dev cases. Without a "before" result, you cannot prove an improvement.

**Keep everything else the same** for each run: the same cases, graders, model settings and starting data. Reset the
database before each run, because refunds and cancellations change it.[^sg17]

### The numbers

| Number | How to calculate it |
|---|---|
| **Pass rate of a case** | Runs that passed / all runs |
| **Overall score** | The average of the pass rates of all cases |
| **Group result** | Cases that passed all their runs, for example "3 of 4". For the target group, also write the runs, for example "11 of 15 runs" |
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

Shreya usually uses pass@k, and pass^k only for tasks that must never fail.[^oh12b] But to compare **before and after**, use
the number of runs that passed, because pass@k can hide a drop (see step 4b). More detail:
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
| **4** | **Other capability** | Not worse than before | Read what changed |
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

## Step 8. Freeze, then run the test cases once

1. **Choose the final version:** the one that best fixes the target failure, with no broken critical or regression case. It
   does not need the highest score.[^r543]
2. **Save it** (code, prompt, model and settings) **before** you see a test result.
3. **Run the test cases once**, on the starting agent and on the final agent. Read each group again.

| Result | Meaning[^r543] |
|---|---|
| Close to the dev result | Good sign. With few test cases, it is only weak evidence *(our reasoning)* |
| Much lower | The fix probably fits only the dev cases |

**If the result is bad,** go back to step 3 and get **new** test cases for the next final check. The old ones are no longer
hidden.[^r511]

## Step 9. Release, monitor, and continue

**Before release (optional, for a bigger decision):**
- Run the old and the new agent on the **same** large set of messages, and compare the failure rates. *(Our reasoning)*
  DoorDash measured hallucinations on thousands of simulated conversations, and the gain also held in production.[^r523]
- If you have enough users, do an A/B test, as Glean does.[^glean]

**After release:**

| Do this | Why |
|---|---|
| Add the fixed, important cases to CI as **regression** cases | The failure cannot come back without a warning[^r314] |
| Also keep some **capability** cases in CI | They block only when they fall below their baseline[^r314] |
| Measure the failure rate on a **random sample** | Your chosen cases cannot show how common it is now |
| Watch response time, cost and tool calls | Quality can stay the same while the agent becomes slow or expensive[^r343] |
| Look at segments (store, user type), not only the average | An average can hide one broken segment[^glean] |
| Read conversations regularly | Judges find only the failures that you know[^r343] |
| Add each new confirmed failure as a case | The test set grows from real behavior[^r344] |

**CI is not the place to experiment.** It is slow and expensive. Experiment on your dev cases, and use CI to catch
regressions.[^l6]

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
- [ ] I have target, regression and critical cases from real conversations (about 20 to 30 in total).
- [ ] The target cases really fail now.
- [ ] Each case has graders that fit it. The judge is validated and frozen.
- [ ] The cases are split, and dev and test both have target cases.
- [ ] Target and critical cases run 5 times each.
- [ ] I have a "before" result for **each group**.

**For each change**
- [ ] One thing changed. Same cases, graders and starting data.
- [ ] I looked at **each group**, not only the score.
- [ ] I read the conversations that went from Pass to Fail.
- [ ] I ran a promising change again.
- [ ] The result and the decision are recorded.

**Before release**
- [ ] The final version was saved before the test run. The test cases ran once.
- [ ] The target is fixed, **and** no critical or regression case broke.
- [ ] The new regression cases are in CI, and monitoring is on.

### Experiment record

Use one row for each change. Keep the rows of failed changes too.

| Version | Change (one thing) | Layer | I expect | Target | Critical | Regression | Score | Cost | Decision and why |
|---|---|---|---|---|---|---|---|---|---|
| Start | None | | | 0 of 5 | 4 of 4 | 8 of 8 | | | Baseline |
| 1 | | | | | | | | | |

## Common mistakes

| Mistake | Do this |
|---|---|
| Decide with the overall score, because it is one simple number | Decide with the groups. The score is only a summary |
| Test only the target failure | Add regression and critical cases |
| Build an eval for a fix that you already know | Fix it now |
| Change many things at once | One change for each measurement |
| Invent cases | Use real conversations, mainly failed ones |
| Put the target judge on every case | Only where that failure can occur |
| Use an average for critical cases | Count only the cases that passed all runs |
| Put one store's answer in the prompt | Fix the cause, for example the search |
| Use corrected prevalence on chosen cases | Only on a random sample |
| Run the test cases many times | Once, after the freeze |

## Where the sources differ

| Topic | Difference | What we use |
|---|---|---|
| **Split the agent's cases into dev and test?** | Reader and HW8: yes.[^r511] Office hours 8 Nov (Shreya, speaker taken from context): the split is only for judges, and the agent's cases have no split.[^oh8] In lecture 7, her own experiment did use dev and test tasks[^l7d] | Split when you do many experiments, and always for automated search |
| **How many looks at the test cases?** | Reader: once. Hamel, about judge test sets: a few looks can be acceptable, many are not[^oh12] | Once |
| **How many runs for each case?** | Reader: 5 for each case,[^r32] but its CI example runs regression cases once.[^r33] HW8: 5 for write cases, 1 for the others | 5 for target and critical cases. At least 1 for the others (then k = 1), and repeat if a result changes |
| **How many regression cases?** | Shreya: about half.[^oh1] Hamel: most people have too many[^l5] | Few, and only important ones |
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

[^hw8]: [HW8 handout](../../homework/module-5/hw8.md), the reference cases patch, and the code in `optimize/`
    (`runner.py` for the score, `workflow.py` for the split, `program.md` for the loop's keep rule).
[^r142]: Course reader, section 1.4.2 (coverage set and challenge set).
[^r312]: Course reader, section 3.1.2.
[^r314]: Course reader, section 3.1.4.
[^r315]: Course reader, section 3.1.5.
[^r32]: Course reader, section 3.2.
[^r33]: Course reader, section 3.3.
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
