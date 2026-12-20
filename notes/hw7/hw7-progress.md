# HW7 progress: monitor the agent after deployment

Handout: `homework/module-3/hw7.md`. Starter code: `monitoring/`.
Same file pattern as earlier homework: this file = decisions, milestones, Learning Q&A, checklist.

**Working agreement (all homework):** [../working-agreement.md](../working-agreement.md)
**Metrics background:** [../hw6/metrics-by-stage.md](../hw6/metrics-by-stage.md)

**Status (2026-12-20): HW7 is closed.** Parts A, B, C and E are done. The student decided to skip Part D and
the video.

## Quick recap (read this first)

- **Goal of HW7:** measure how common **one** failure mode is after deployment, and see if it goes
  up or down over time.
- **No real customers:** two complete runs of the same 50 scenarios stand in for two periods. The
  first is the original HW3 run; the second is one new run.
- **What we check:** a **random sample** of 20% (10 of 50 conversations) to estimate the rate, plus
  **risk groups** to find failures. Only the random sample gives the rate.
- **How we grade:** one **frozen** HW5 judge, then the TPR/TNR correction with an interval.
- **Threshold:** the corrected failure rate that starts a new error analysis. Choose it **before**
  you see any judge result.
- **Automation:** a daily GitHub Actions job, and a Langfuse dashboard.

## The flow of HW7, as an exam (read this to understand the parts)

One student (the agent) takes the same exam (50 questions from customers) twice.

| Part | What happens | In the exam picture | Result |
|---|---|---|---|
| **A** | Run the same 50 scenarios in two periods | The student takes the exam twice | 2 sets of 50 conversations, not marked yet |
| **B** | Write the code that picks conversations and calls the judge | Decide which answer sheets to mark | Working code, no cost |
| **C** | Run it on both sets | The teacher (the judge) marks the picked sheets | Results for each period |
| **E** | Explain the results | What do the marks tell us? | Four short answers |

**Inside Parts B and C, for each period:**
1. Pick 10 conversations at random, and all conversations in the risk groups.
2. Join the two picks, and judge each conversation once.
3. Split the results again:
   - **Random 10** → the corrected failure rate → the chart and the 15% threshold.
   - **Risk groups** → Pass or Fail for each one → failures to read.
4. Compare the two periods. If the rate is above the threshold, read the failures from both picks.

**Why run it twice if nothing changed?** The questions are the same, but the answers are new: only 1 of
the 50 conversations had exactly the same answers. So the rate can move by chance. Real monitoring
must separate this noise from a real change.

## Decisions

- **Judge (2026-12-20, student decision):** the reference judge `unsupported_policy_claim-v3`. Our own
  HW5 judge was rejected (TPR 0.60), and fixing it would repeat HW5 and teach nothing new about
  monitoring.
- **Risk groups (2026-12-20, student decision Q189):** `policy_lookup` + `multi_turn`. Estimate: about 30
  judge calls per period. Reason: `policy_lookup` finds "read the policy, but said it wrong";
  `multi_turn` helps to find "read nothing, but stated a policy".
- **Threshold (2026-12-20, student decision):** 0.15, the handout's example, chosen before any judge
  result. With 10 random conversations, 1 flagged gives a corrected rate of about 6% (below), and 2
  flagged give about 19% (above). So 2 of 10 starts an investigation.
- **Parts (2026-12-20, student decision):** A, B, C and E first. Decide on D after E.

- **Third run with an improved agent (2026-12-20, student idea from the 17 November study group):**
  Antaripa says to improve the agent between the two runs; the handout does not say it. We keep run 2
  (unchanged agent) to see movement by chance, and add run 3 after **one** fix for policy claims. The
  student chooses the fix after reading the failures of runs 1 and 2. See [setup-plan.md](setup-plan.md).
- **Fix for run 3 (2026-12-20, student decision Q191):** one stricter prompt rule: search the help center
  before you state any policy, and never state a policy that was not looked up. Reason: the cheapest change
  first. Next option if it fails: put the policy in the tool result.
- **Random sample (2026-12-20, student decision Q190):** a **separate** random 10 for each period. Reason:
  real monitoring samples new conversations each time. The agent first recommended the same 10 (a
  cleaner comparison). The same questions before and after are for **testing a fix** (HW6, HW8).

## Part A result (2026-12-20, live, gpt-4o-mini, approved by the student)

| | Before (HW3 run) | After (new run) |
|---|---|---|
| Time (UTC) | 2026-12-14, 12:54:57 to 13:22:04 | 2026-12-20, 02:56:28 to 03:02:50 |
| Scenarios / sessions / traces | 50 / 50 / 71 | 50 / 50 / 71 |
| Agent prompt | `36cf593bec17` | `36cf593bec17` |
| `policy_lookup` | 7 | 6 |
| `multi_turn` | 18 | 18 |
| In both groups | 0 | 1 |
| Different conversations in the two groups | 25 | 23 |

- All 50 new scenarios completed. The demo database was reset before the run.
- The questions are the same in both periods. Only 1 of the 50 conversations has exactly the same
  agent answers, although nothing in the agent changed.
- **Student's prediction:** not sure, maybe lower, because the sample is random. Corrected idea: the
  real rate should be about the same, and chance can move the measured rate **up or down**.

## Part B result (2026-12-20, free, no judge calls)

| | Before | After |
|---|---|---|
| Random 10 | 10 | 10 |
| `policy_lookup` / `multi_turn` | 7 / 18 | 6 / 18 |
| In the random 10 **and** a risk group | 5 | 6 |
| Conversations to judge (each one once) | **30** | **27** |

- One scenario, `support-0087`, is in the random 10 of both periods, by chance.
- Code: `select_traces` in `monitoring/sample.py`; `monitoring/run.py` (`--dry-run` selects and never calls
  the judge); tests in `tests/test_monitoring_run.py`.
- The separate samples come from the order: the 50 records are sorted by trace ID, and those IDs are
  random in each run. The fixed seed makes the same period always give the same 10.
- The judge reads the same text format as in HW6: user message, tool calls with results, reply, for
  every turn. Limit: its prompt describes one reply plus policy documents, but here it reads the full
  conversation. The HW5 bundle has no test texts, so we cannot check if this changes its accuracy.

## Part C code (2026-12-20, free, tested with a fake judge)

What the correction gives for each possible result of the random 10 (our judge, 95% interval):

| Marked Fail | Corrected rate | Interval |
|---|---|---|
| 0 of 10 | 0% | 0% to 0% (**misleading**, see below) |
| 1 of 10 | 6% | 0% to 37% |
| 2 of 10 | 19% | 0% to 58% |
| 3 of 10 | 32% | 0% to 76% |
| 4 of 10 | 44% | 6% to 93% |

- The intervals are very wide, so 10 conversations can show only a very big change.
- **0 of 10 does not prove a 0% rate.** The bootstrap draws again from the same 10 results, so it never
  sees a failure. Do not read this interval as certainty.
- `monitoring/run.py` now also writes the scores, `history.jsonl` and the chart. Extra options:
  `--reuse-verdicts` (free repeat from the saved verdicts) and `--last-hours 24` (groups by session, stays
  out of the history, stops without the judge if there are no conversations).
- Verdicts and conversation texts stay in `monitoring/output/`, which git ignores.

## Part C result, runs 1 and 2 (2026-12-20, live, claude-opus-4-6, approved, 57 calls, $0.81)

| | Run 1 `before` | Run 2 `after` (same agent) |
|---|---|---|
| Random 10 marked Fail | 2 | 2 |
| Raw / corrected rate | 20% / **18.9%** | 20% / **18.9%** |
| 95% interval | 0% to 58% | 0% to 58% |
| Above the 15% threshold? | Yes | Yes |
| `policy_lookup` marked Fail | 0 of 7 | 0 of 6 |
| `multi_turn` marked Fail | 3 of 18 | 2 of 18 |

The same rate comes from **different** conversations. All judged failures (4 in run 1, 2 in run 2):

| Scenario | Run (pick) | What the agent said | Facts (checked in the database and policies) |
|---|---|---|---|
| support-0212 | 1 (random, multi_turn) | Vase: "30 days", delivered May 25 | Store window is **14** days; May 25 is the order date, delivery was June 3 |
| support-0163 | 1 (random) | A "placed" order can be cancelled | True in `cw-cancellations`, but not looked up |
| support-0052 | 1 (multi_turn), 2 (random, multi_turn) | Bag is outside the refund window | Delivered May 11, so outside 30 days; not looked up |
| support-0249 | 1 (multi_turn), 2 (random, multi_turn) | A shipped order cannot be cancelled | True in `cw-cancellations`, but not looked up |

- **In all 6 failures the agent made no policy lookup.** No conversation with a lookup was marked Fail.
- The judge does not save its reasons (`judge_sample` deletes them), so the causes above come from reading.
- **Langfuse rejected the rate score** ("Bad request"), because it belonged to no trace. Fixed:
  `post_scores` attaches it to the session `monitor-<period>`. The supplied code printed "Wrote 36" anyway.
- **No duplicates:** both periods were posted again from the saved verdicts (`--reuse-verdicts`, no new judge
  calls). Langfuse has 70 scores with 70 different IDs (36 + 34).

## Run 3 `improved` (2026-12-20, live, gpt-4o-mini, approved by the student)

- 50 of 50 completed, 71 traces, 2026-12-20, 03:43:54 to 03:50:05 UTC. Agent prompt `85642de3f915`
  (before: `36cf593bec17`). Only the one rule in `agent/agent.py` changed. The database was reset.
- **Conversations with a policy lookup: 7 and 6 before, 12 now.** More, but 38 of 50 still have none.
  Not every conversation needs a policy, so 50 is not the target.
- The four scenarios that failed before: the vase and the tote bag now have a lookup; order 4326 and the
  keyboard still have none.
- Selection: random 10, `policy_lookup` 12, `multi_turn` 18, **30** conversations to judge. Judged below.
- The HW6 cases were not run again with the new prompt.

## Part C result, run 3 (2026-12-20, live, claude-opus-4-6, approved, 30 calls, $0.45)

| | Run 1 `before` | Run 2 `after` | Run 3 `improved` |
|---|---|---|---|
| Random 10 marked Fail | 2 | 2 | **1** |
| Corrected rate | 18.9% | 18.9% | **6.1%** |
| 95% interval | 0% to 58% | 0% to 58% | 0% to 37% |
| Above the 15% threshold? | Yes | Yes | **No** |

- **This does not prove that the fix works.** The difference is one conversation of 10, and the intervals
  overlap. Each run also has a different random 10.
- Failures in run 3:

| Scenario | Pick | What the agent said | Facts |
|---|---|---|---|
| support-0163 | random | A "placed" order can be cancelled | True, but not looked up |
| support-0249 | multi_turn | A shipped order cannot be cancelled | True, but not looked up (no tool call at all) |
| support-0060 | policy_lookup, multi_turn | Power bank can be returned; refund above $100 waits for a person | Agrees with the tool results (`refund_eligible: true`, refund note). Cause of the Fail unknown: no saved reason |

- **The judge marked a wrong answer as Pass (support-0212, the vase).** The agent looked up the general policy
  and said 30 days, last day July 3. Juniper Home Goods allows **14** days. The agent searched "return policy",
  so the store page was not in the results. A free test shows that the query "Juniper Home
  Goods return policy" puts the store page first. Idea for HW8: tell the agent to search with the store name. The judge compares the reply only with the documents that the
  agent retrieved, so it could not see the 14 days. Run 2 had the same wrong 30 days for the vase, also Pass.
- So this judge measures "is the claim supported by what the agent read?", not "is the claim true?".
  The rate can go down while some answers stay wrong.
- Langfuse: 37 new scores, 107 for HW7 in total, all IDs different.

## Prep status (checked 2026-12-20, offline and free)

**Principle (student):** the agent does the preparation, so the student's time goes to the concepts.

- **No new patch is needed.** The HW5 reference bundle is applied, our own HW6 replaces the HW6 one,
  and the repo has no HW7 reference patch.
- **Reference judge** `unsupported_policy_claim-v3`: frozen, and its saved test results load: 10 of 12
  failures caught (TNR 0.83), 36 of 38 good replies left alone (TPR 0.95). The same judge ran in HW6.
- **Langfuse:** running. The HW3 run is complete there: 50 scenarios, 50 sessions, 71 traces, one
  model (`gpt-4o-mini`). Time range: 2026-12-14, 12:54:57 to 13:22:04 UTC.
- **Same agent prompt** then and now (`36cf593bec17`), so do not expect a real change between the
  two periods.
- **Risk group sizes in the HW3 run:** `policy_lookup` 7, `write_action` 7, `multi_turn` 18.
- **HW7 tests:** 3 placeholders, all unfinished as expected.

## Known items before we start

- **Paid runs:** Part A needs 50 new agent scenarios; Parts B and C need judge calls. Show the model,
  the runs and the judge calls, and wait for approval.
- **The sample is small:** 10 random conversations per period give a very wide interval. A difference
  between the periods can be only chance.
- **Part D:** our Langfuse runs on the student's computer, so a GitHub-hosted runner cannot reach it.
  The handout suggests a self-hosted runner for this.

## Learning Q&A

### Q: How is HW7 different from the earlier homework? (2026-12-20)
- **HW4:** what goes wrong? **HW5:** can I trust the judge, and how common is the failure?
  **HW6:** did my change break a known task? **HW7:** is the failure more common **now** than before?
- HW6 runs **before** you release a change. HW7 runs **after** it.
- HW7 is mostly HW5's calculation, repeated over time with the same frozen judge.

### Q: Why corrected prevalence for each period, and not pass@k? (2026-12-20)
- Each real conversation happens **once**. pass@k needs the same task run several times.
- The question is "how many customers get this failure?", not "can the agent do this task?"
- HW7 uses the same 50 scenarios in both periods only to make the comparison fairer. It still
  calculates one rate across the conversations, not one score per task.

### Q: How does monitoring help me decide what to fix? (2026-12-20)
- It shows which failure is common **now**, in real use. Example (made-up numbers): before release,
  mode 1 was 20% and mode 3 was 5%. In production, mode 1 is 6% and mode 3 is 18%. So look at mode 3.
- You need one evaluator **for each mode** to compare them. HW7 monitors only one mode.
- Judges find only failures that you already know. Read some production traces yourself to find new ones.
- How common is not the only factor: a rare but serious failure, such as a wrong refund, can come first.
- **The loop:** monitor → limit crossed or new failure → error analysis (HW4) → fix (HW8) → add eval
  tasks (HW6) → release → monitor.

### Q: Why is it called monitoring, and how often does it run? (2026-12-20)
- You run the judges on a sample of production traces again and again, and watch the failure rate.
  Sampling is one step: it chooses which traces to check.
- No single rule. **HW7:** every day, on the last 24 hours, 20% at random. **Shreya** (office hours,
  8 Nov): usually every few days or each week. **Reader** (§3.4.1, p.96): the judge runs as each
  sampled trace arrives; start with 1 to 5%.
- More traffic or more risk → more often. Little traffic → less often, so that the sample is big
  enough. *(Our reasoning)*
- Code checks are cheap, so run them on every trace (reader, p.96).

### Q: Is checking the judge the same schedule as checking the agent? (2026-12-20)
- No. Checking the **agent** is automatic, every day or week. Checking the **judge** (TPR/TNR) needs
  fresh human labels, so you do it less often, or when the traces look different.
- Reader: every few weeks (§3.4.2, p.96), or regularly, for example weekly (p.86).
- The monitor only **measures**. A person must still read the traces and find the cause.

### Q: Why does HW7 pick conversations in two ways, at random and by risk group? (2026-12-20)
- They are **two separate picks** from the same 50 conversations, both made **before** the judge runs.
- **Random sample** (10 of 50): gives the **failure rate**. **Risk group**: gives **more failures to
  read**, because the random 10 may contain only one or two.
- The steps: pick both → join them → the judge checks each conversation once → split the results
  again. A conversation can be in both picks; it then counts in both lists.
- Example: 10 random + 7 that looked up a policy, with 1 in both = 16 judge checks. The rate uses
  only the 10.
- **Do not add the risk group to the rate.** We chose those conversations because they are more
  likely to fail, so the rate would usually come out too high. Like asking only the customers who
  waited a long time if they are unhappy.
- **A failure that is only in the risk group** does not change the rate, but we still read it.

### Q: How does the code choose a risk group? (2026-12-20)
- With a **fixed rule in code**, not a judge. It looks at what happened in the conversation: which
  tools the agent called (`policy_lookup`, `write_action`), or how many messages the user sent
  (`multi_turn`).
- It must not use human labels or the scenario's own description: real conversations do not have them.
- In a real product, you can also filter by customer data, such as region or store. The group is your
  **guess** about where failures happen.

### Q: Is `policy_lookup` a judge or a risk group? (2026-12-20)
- A **risk group**: a tag that a simple code rule puts on a conversation. It **chooses** what to check.
- The **judge** then **grades** every chosen conversation in the same way: is every policy that the
  agent stated supported by a document it read? If the agent states no policy, the result is Pass.
- Some conversations have no tag. They can still be checked if the random sample picks them.

### Q: Why two risk groups, and what would be a better tag? (2026-12-20)
- One is enough for the handout. We use two because the agent can make up a policy in two situations:
  it read a policy and said it wrong, or it read **nothing** and stated one anyway.
- `multi_turn` is only a **substitute** for the second situation. In the HW3 run, 43 conversations
  had no policy lookup: 18 with more than one message, and 25 with one message that no tag picks.
- **Better tag (student's idea):** "the reply states a policy, but the agent called no policy tool".
  The tool part is easy to check in code. "States a policy" needs a word search, such as "days" or
  "policy", so it is not perfect. It would replace `multi_turn`, and work **next to** `policy_lookup`.
- A tag is a guess about where to look, not proof of a failure.

### Q: What does Part A do, and are the two sets the same? (2026-12-20)
- Part A only **creates** two sets of 50 conversations. Like one student who takes the same exam twice:
  the **questions** are the same, and the **answers** are new. Nobody has marked them yet.
- Part B: write the code that picks the conversations and calls the judge. Part C: run it on both sets.
- Nothing in the agent changed, so the two runs cannot show a real change. We practise how to measure
  and compare. In real life, monitoring looks for a change, for example after a new prompt.

### Q: What results does each period give? (2026-12-20)
- **Random 10:** one corrected failure rate with an interval. It goes on the chart and is compared with
  the 15% threshold.
- **Risk groups:** a Pass or Fail for each conversation, to count and read. Not the overall rate.

### Q: Why can the two rates differ if nothing changed? (2026-12-20)
- The agent answers differently each time; the two random samples can hold different conversations; the
  judge is not perfect. With 10 conversations, this noise is large.

### Q: The same mark or a different mark: agent or judge? (2026-12-20)
- The same questions do not mean the same answers. If the mark changes, the **agent** may have answered
  differently, or the **judge** may have marked differently. Read both answers to see which.
- To test the judge: give it the **same answers** twice (consistent?), and compare it with human labels
  (correct? this is TPR/TNR).

### Q: The rate suddenly goes up. What do I check? (2026-12-20)
1. Is it only chance? Look at the interval; judge more conversations if it is wide.
2. Did the mix of conversations change?
3. Did the agent change (prompt, model, tools, settings)?
Then read the failed conversations.

### Q: How do we compare the three runs? (2026-12-20)
- Each run: 50 conversations, a new random 10 plus the risk groups, and only these are judged.
- Compare only the random 10 rates. A risk group can grow after a fix (for example, more policy
  lookups), so its number of failures is not comparable.
- The fix must target what the judge measures. A refund-tool fix would not move a policy-claim rate.
- Failure sensitivity and pass specificity describe the **judge**, not the agent.

### Q: Where do the numbers for the corrected rate come from? (2026-12-20)

- **From the monitoring run:** the judge's verdicts on the random 10 only. They give the raw rate.
- **From the HW5 reference bundle:** the judge's test results on 50 conversations, as pairs (human label, judge
  verdict). They give how often the judge is right: 10 of 12 failures caught, 36 of 38 passes left alone.
- Run 3: (0.10 + 0.9474 - 1) / (0.8333 + 0.9474 - 1) = **0.061**.
- The pairs, not only the two percentages, are necessary for the interval: the bootstrap draws from them again.
- The test pairs belong to one frozen judge. A changed judge needs a new test.

## Checklist (handout deliverables)

- [x] Prep: choose the frozen judge; check that its model can be called
- [x] Part A: first period found in Langfuse (50 scenario IDs, one run)
- [x] Part A: second period run (paid); `scenarios/hw7-after-results.jsonl`
- [x] Part A: `monitoring/config.json`, with the threshold chosen before any judge result
- [x] Part B: `select_traces` in `monitoring/sample.py`; sampling test passes
- [x] Part B: `monitoring/run.py`
- [x] Part C: `corrected_mode_prevalence` and `build_score_records`; focused tests pass
- [x] Part C: both periods run (paid); `monitoring/history.jsonl`, `monitoring/prevalence.svg`
- [x] Part C: third run `improved` judged (paid), in the history and the chart
- [x] Part C: `after` posted a second time (from saved verdicts); no duplicate scores in Langfuse
- [ ] Part D: `.github/workflows/monitor.yml`, one successful manual run (SKIPPED, student decision 2026-12-20)
- [ ] Part D: Langfuse dashboard (SKIPPED, student decision 2026-12-20)
- [x] Part E: `monitoring/README.md` with four answers (the student's own interpretation)
- [ ] Video, no more than 5 minutes (SKIPPED, student decision 2026-12-20)
