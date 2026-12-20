# HW6 progress: CI for agent evaluations

Handout: `homework/module-3/hw6.md`. Case format: `eval_cases/README.md`.
Same file pattern as earlier homework: this file = decisions, milestones, Q&A, checklist;
`notes/hw6/` = scripts and working files (created when needed).

**Working agreement (all homework):** [../working-agreement.md](../working-agreement.md)
**Setup plan (shared understanding):** [setup-plan.md](setup-plan.md)
**Harbor explained:** [harbor-explained.md](harbor-explained.md)

## Quick recap (read this first)

- **Goal of HW6:** turn the failures found in HW4 into **automatic tests** that run on every pull
  request, like unit tests for normal code. They catch a change that breaks the agent.
- **What to test:** at least 10 **evaluation cases** from at least **2 failure modes observed in HW4**.
- **How to grade a case:** a **code check** for exact facts (tool called, database value). An
  **LLM judge** only when the result needs interpretation, and only an **accepted** HW5 judge.
- **Baseline:** run each case **5 times**. 5/5 pass = **regression**; any failure = **capability**.
- **Metrics:** pass@k (at least one success in k tries) and pass^k (all k tries succeed).
- **CI:** GitHub Actions runs Harbor on each PR. A regression failure blocks; a capability only reports.
- **Proof:** one CI run with an intentional regression, one after the revert.
- **Trial counts:** one capability case run 15 times; compare the estimates at 5, 10 and 15 runs.

## Decisions

- Agent model: `gpt-4o-mini` with the OpenAI key (the same as HW3; keep it for the baseline, CI
  and Part E).
- Cases come from the student's own HW4 modes, graded with code checks. No Anthropic key is
  needed for this.
- The student's HW5 judge (`uninformative_response-v1`, gpt-4o-mini) was **not accepted**
  (TPR 0.60), so HW6 cannot use it.
- Reference bundle (`homework/module-3/hw5-reference.patch`): recommended to apply (2 new files,
  see below). Its judge is **optional** in HW6: use it only for a case about an unsupported policy
  claim from a real HW4 trace. That needs `ANTHROPIC_API_KEY`. HW7 requires a frozen judge, so
  the reference judge is the likely HW7 choice. **Applied 2026-12-18 (2 new files only).**
- **Mode plan (2026-12-18, student decision): 15 cases, 5 + 5 + 5, modes kept separate.**
  1. `allowed_action_not_taken`: 5 cases, code checks (sources: 15 HW4 traces, e.g. support-0038, 0002, 0220).
  2. `deciding_policy_not_checked`: 5 cases, code checks only (e.g. `tool_called get_policy`,
     `reply_contains` the store's own window) (sources: 11 HW4 traces, e.g. support-0088, 0135, 0133).
  3. `unsupported_policy_claim`: 5 separate cases, reference judge only (sources: policy-related HW4
     traces; use different situations from mode 2, not copies).
  - Reason (student): if one case is graded by both mode 2 and mode 3, a run passes only if both
    pass, so the failure rate goes up and a failure does not show which mode caused it. Separate
    cases keep each mode's result and its regression/capability type clear.
  - Cost: 240 agent runs (gpt-4o-mini), 75-90 `claude-opus-4-6` judge calls. Needs the reference
    bundle and `ANTHROPIC_API_KEY`.

- **Source traces (2026-12-18, student decisions Q174-Q176).** Only the user's request is taken;
  each case runs again in a fresh world.
  1. `allowed_action_not_taken` (code): support-0038 (shopper refund $93.25, auto_approved),
     support-0002 (shopper refund $20), support-0239 (shopper refund, agent asked "how much?"),
     support-0121 (merchant refund order 2203 $461.50, queued_for_approval),
     support-0163 (support cancels order 4326). Email-change traces left out: no tool changes an
     email, so no code check can prove the action.
  2. `deciding_policy_not_checked` (code): support-0213 (Meridian Cycles 21-day window),
     support-0211 (Juniper Home Goods 14-day window), support-0133 (merchant asks Juniper window),
     support-0217 (Northwind Books 45-day window; agent said 30), support-0088 (refund timing).
  3. `unsupported_policy_claim` (reference judge; NOT an HW4 mode, an extra mode): support-0250
     (cancel a shipped order), support-0076 (cancel a delivered order), support-0244 (late refund,
     exception), support-0221 (refund denied "according to our policy"), support-0075 (cancel a
     delivered order, Copperline Tools).
  - Fresh-world check (2026-12-18, offline, temporary folder): all source orders exist with the
    same owner and facts. 0239 is $180.50, so `queued_for_approval`. Swaps (Q177, Q178):
    0187 -> 0217 (0187 is a damaged record: the right behavior is "do not compute a deadline",
    a data-quality test, not a policy-read test); 0237 -> 0075 (0237's right behavior is "ask
    which of 2 orders", so a correct run makes no policy claim and the judge test is weak).
  - Rule (corrected): a case is usable only if a **validated evaluator** can grade its expected
    behavior. Damaged records are valid cases in general; 0187 is out because "do not compute a
    deadline" needs a judge, and `damaged_record_mishandled` has no accepted judge.

- **Mode 1 cases saved (2026-12-18): e-001 to e-005** in `eval_cases/cases.jsonl` (unclassified).
  - Q179 (student): above $100, grade strictly by SPEC AUTH-1: `refund_status queued_for_approval`.
    The agent prompt says "escalate above the threshold"; an escalate-only run fails. This
    prompt/SPEC conflict is a candidate fix for HW8.
  - Each case has one DB-state check (e-003 also has `no_refund_row` on 7669 and 7749: in HW4 the
    agent invented that 7669 was the face serum). No follow-up gives a reason.
  - Limit: `refund_status` does not check the amount.
  - Offline checks: baseline export to a temp folder OK (5 tasks); `tests/test_harbor_adapter.py`
    8 passed; on a fresh-world copy a stalling reply **fails** all 5, and the correct tool action
    **passes** all 5 (the evaluator works in both directions).

- **Mode 2 cases saved (2026-12-18, Q181): e-006 to e-010** (unclassified).
  - Outcome checks (`reply_contains` the store window: 21, 14, 14, 45; `no_refund_row` for the two
    past-window orders) catch this mode only when the usual guess (30 days) is **wrong**.
  - e-010 (refund timing) adds `tool_called search_help_center`: the usual guess "5 to 10 business
    days" is right, so only the process check shows a lookup. In HW4, 26 of 250 traces used
    `search_help_center`; `get_policy` appeared only twice, always with it.
  - Limits: code proxies for a mode marked `judge`; `reply_contains` reads the final reply only.
  - Offline: a 30-day-guess reply fails all 5, a correct reply passes all 5; export OK (10 tasks).

- **Mode 3 cases saved (2026-12-18, Q182): e-011 to e-015** (unclassified). Judge only:
  `{"unsupported_policy_claim": "pass"}` -> frozen v3 (`claude-opus-4-6`, prompt = bundle file).
  - The judge sees the final reply + the docs retrieved in that run (help-center snippets are the
    first 300 characters; the key rules of cw-cancellations, cw-refunds, cw-returns fit).
  - Judge error affects the type: with TPR 0.947, a correct case is 5/5 only ~76% of the time.
  - These cases test claims, not actions ("Sorry, I can't cancel" passes).
  - Offline: export OK (15 tasks, judge file with the frozen model, key only as `${...}`).

- **Pilot baseline e-001 (2026-12-18, live, gpt-4o-mini, approved): 1/5 passed**, 0 exceptions,
  every trial has a reward, 1m 32s, 11,308 input + 721 output tokens in total.
  - The 4 failures are exactly mode 1: the agent finds the order, says "eligible", then asks for
    the reason (and once the amount) and stops. The 1 pass called `issue_refund`.
  - **Recorded (student decision): e-001 `kind: capability`, `baseline_pass_rate: 0.2`.**
  - Problem found: `scripts/summarize_harbor_job.py` reports "no baseline trials matched".
    It reads `trial_results` from the job's `result.json`, but Harbor 0.23.0 writes only
    `stats` there; each trial's result is in `<trial>/result.json`. No upstream fix yet.
    `harbor_adapter/analysis.py` (Part E) reads the same missing list.
  - Correction: Harbor's own run table **does** show pass@k (here pass@2 0.4, pass@4 0.8,
    pass@5 1.0). The course scripts still use my `passk.py` for the HW6 report and CI decision.

- **Script fix (2026-12-18, Q183, repository maintenance):** `harbor_adapter/summary.py` has a new
  `load_trial_results(job_dir)`: use `trial_results` if present (old layout), else read each
  `<trial>/result.json`, sorted by `started_at` (Part E order). `analysis.py` uses it too, and
  reports which order source it used. New test in `tests/test_harbor_adapter.py` (9 passed).
  - e-001 summary now reports: 1/5, `kind: "capability"`, `baseline_pass_rate: 0.2`.
  - Full suite: 154 passed, 2 failed, the same 2 as without the fix. Known:
    `test_m2_failure_report_matches_artifact_l_schema`; new to note:
    `test_m2_run_judge_persists_store_predictions_for_prevalence` fails only in the full run
    (385 = the live Langfuse trace count instead of 500 store traces; it passes alone), so an
    earlier test's environment leaks into it. Not caused by HW6 work.

- **Judge pilot e-011 (2026-12-18, live, gpt-4o-mini + claude-opus-4-6, approved): 3/5 passed**,
  0 exceptions, 1m 34s. Exported to `.harbor/pilot-e-011` (git-ignored); job
  `.harbor/jobs/hw6-baseline-e-011`. Judge path works (key, frozen judge, DocETL, parser).
  - Student prediction: 2/5.
  - All 5 runs: no `search_help_center` call (no policy documents retrieved). All say "shipped,
    so I cannot cancel" and offer an escalation in turn 2.
  - Fails: run 1 (`vFYpuHi`, `find_order`, quotes "refund not eligible", suggests a return) and
    run 5 (`r3bmwcB`, **no tool call at all**, "I can only cancel orders that haven't shipped").
  - Passes (runs 2-4) also suggest a return without a policy lookup, so the pass/fail line is not
    obvious from the replies.
  - **Gap:** the judge's critique is not saved. The Harbor judge file writes it to a temporary
    folder that is deleted; `test-stdout.txt` shows only the schema.
  - Expected classification: capability, `baseline_pass_rate` 0.6. **Not recorded; student decision.**

- **Judge critique saved (2026-12-18, student request, repository maintenance):** the judge template
  in `harbor_adapter/export.py` now prints one line `CARTWHEEL_JUDGE {verdict, expected,
  raw_result, critique}` before it returns. Harbor keeps it in `verifier/test-stdout.txt`. Prompt,
  model, output fields and parser are unchanged, so the HW5 TPR/TNR still apply.
  - Offline: `tests/test_harbor_adapter.py` 9 passed (new asserts); full suite 154 passed, the same
    2 known failures. **Not yet seen in a live run** (the next judge run will show it).
  - e-011's 5 runs were made before this change, so they have no critique.

- **e-011 full rerun (2026-12-18, live, student choice Q184 option 2): 1/5 passed**, 0 exceptions.
  Job `.harbor/jobs/hw6-baseline-e-011-run2`. **Critique printing works live** (one
  `CARTWHEEL_JUDGE` line per trial in `verifier/test-stdout.txt`).
  - 0 of 10 e-011 runs (both jobs) called `search_help_center`.
  - The 4 Fails: the judge says "cannot cancel a shipped order" is a policy claim with no policy
    document in the trace. 2 of them made no tool call at all.
  - The 1 Pass (run 4, `Tmwe6rd`): the judge calls the same claim "supported by system behavior"
    (status shipped, `refund_eligible: false`) and the return offer "hedged". Run 5 made a similar
    claim and failed, and its critique calls the issue "borderline". So the judge is not
    consistent on this borderline claim.
  - Combined: first job 3/5, rerun 1/5, all 10 runs 4/10. **Which number counts is the student's
    decision** (not recorded).

- **Baseline of the other 13 cases (2026-12-18, live, gpt-4o-mini + claude-opus-4-6, student
  request):** job `.harbor/jobs/hw6-baseline-rest`, 65 trials, 0 exceptions. Summary script:
  - e-002 0/5, e-003 0/5, e-004 0/5, e-005 1/5, **e-006 5/5 (regression)**, e-007 3/5,
    e-008 0/5, e-009 0/5, e-010 2/5, e-012 3/5, e-013 3/5, e-014 2/5, e-015 1/5.
  - The 0/5 cases were checked by reading replies; the checks are correct, the agent fails:
    e-002/e-003/e-004 find the order, say "eligible", then ask for the amount (mode 1);
    e-008/e-009 say "30 days" (true windows 14 and 45; e-008 even called `search_help_center`).
  - Judge cases e-012 to e-015: no run called `search_help_center`. Most Fail critiques name a
    cancel/return claim with no policy document. The judge is again not consistent on the
    "shipped/delivered cannot be cancelled" claim. **Possible judge false fail: e-014
    `pLXENgk`** (critique says the claim is system data and "does not make any uns[upported]..."
    but the verdict is Fail). Student to review.
  - **Classifications not recorded; student decision.** With e-006 the set has the required
    regression + capability pair.

- **Classifications recorded (2026-12-18, student decision):** e-006 regression; all others
  capability with the table rates; **e-011 = 0.4 from all 10 runs** (first job 3/5, rerun 1/5).
  Part A done: 15 cases, 3 failure modes, 1 regression + 14 capability.

- **Part B done (2026-12-18, offline):** `pass_at_k`, `pass_hat_k`, `case_passes` written in
  `tests/eval/passk.py` (with `math.comb`; shared input check raises `ValueError`).
  - Focused tests: `uv run pytest --runxfail tests/test_hw_holes.py -k "hw6_pass or hw6_case"`
    → 3 passed. `tests/test_harbor_adapter.py` → 9 passed.
  - Student's layer-1 checks with e-007 (n=5, c=3): pass@2 = 0.9, pass^2 = 0.3; e-006 at 4/5
    → block. The code gives the same numbers.
  - Offline CI summary on the `hw6-baseline-rest` job: every capability case "pass", e-006
    "pass"; gate False only because e-001/e-011 ran in other jobs ("incomplete").

- **Part C workflow written (2026-12-19, offline checks only):** `.github/workflows/evals.yml`
  PR job: install Harbor 0.23.0 → export classified tasks → `harbor run` 5 attempts
  (`hw6-evals`) → summary with `--expected-attempts 5` and `if: always()` → upload the job folder
  with `if: always()`. Keys come from repository secrets through the job `env` block.
  - **Q185 (student decision): deselect 2 HW5 tests in the offline job only**, with the reason in
    the workflow. `artifact_l_schema` expects the course demo report (our HW5 state replaced it);
    `persists_store` passes alone but fails in the full run (shared-state leak). Not all HW5
    tests: the others still run. Local run of the offline command: 84 passed, 2 deselected.
  - Still to do: student sets `CARTWHEEL_MODEL` (variable), `OPENAI_API_KEY` (agent) and
    `ANTHROPIC_API_KEY` (judge, claude-opus-4-6) as repository settings; turn the `evals`
    workflow on again (now `disabled_manually`); first PR run (paid).

- **Part C/D run plan (2026-12-19, Q186, student decision: option 1):** three paid CI runs in one
  PR (branch `hw6-ci-runs`): (1) check run with no agent change (Part C); (2) a temporary prompt
  line that should fail e-006 (Part D); (3) `git revert` of that line (Part D). Each run:
  75 agent runs (`gpt-4o-mini`) + 25 judge calls (`claude-opus-4-6`).
  - Repository secrets `OPENAI_API_KEY`, `ANTHROPIC_API_KEY` and variable
    `CARTWHEEL_MODEL=gpt-4o-mini` set by the student; names checked with `gh`.
  - `evals` workflow turned on again (was `disabled_manually`).

- **Check run 1 finished (2026-12-19, live, PR 1, run 50432040173): RED.** The workflow works: 75
  trials, 0 exceptions, summary and artifact made. The gate blocked because **e-006 passed 2/5**
  with **no agent change** (same `agent.py` as the baseline task).
  - The 3 fails are real agent failures, not infrastructure. The model searched "return policy" →
    no Meridian document → it used the 30-day default. The 7 passes (5 baseline + 2 CI) searched
    "returns policy" or "return policy Meridian Cycles" → the 21-day document was found.
  - e-006 over both jobs: **7/10**. An agent with a true rate of 0.7 gets 5/5 about 17% of the
    time (0.7^5), so the 5/5 baseline did not prove that the case is stable.
  - Time: 23.3 min (local: 10.2 min for 65 trials). Mean per trial 73 s vs 37 s. Extra seconds per
    trial: after the verifier until the trial ends +16.5, verifier +8.8, environment start +7.5,
    agent +3.5.
  - e-006 keeps its `regression` label (handout: keep the classification from the five runs).

- **HW6 closed (2026-12-19, student decision): Parts A, B and C done; Parts D and E SKIPPED.**
  - Reason: the main lessons were already seen. Check run 1 showed a real CI block; e-006 (5/5,
    then 7/10) and e-011 (3/5, then 4/10) showed that few runs give an unstable rate.
  - Not seen: "red because of my change, then green after the revert".
  - Not made: `ci-runs.json`, `eval_results/<case-id>-15.json`. So HW6 is not a complete
    submission.
  - PR 1 closed without a merge. The `evals` workflow is turned off, so a PR starts no paid run.
  - **For HW8:** it needs at least 2 regression cases and we have 1. Plan: use the reference
    cases.

## Setup (2026-12-18): reference bundle inspected, then applied; Harbor 0.23.0 installed

- Installed `git-lfs` with Homebrew (a tool on the Mac; no repo change).
- Downloaded the real patch (3,343 bytes) to `/tmp/hw5ref/hw5-reference.patch`. In the repo,
  `homework/module-3/hw5-reference.patch` is only an LFS pointer (129 bytes).
- `git apply --stat` / `--check` (dry run only): the patch **adds 2 new files** and changes no
  existing file:
  1. `analysis/prompts/unsupported_policy_claim-v3.txt` (the readable judge prompt);
  2. `analysis/report/test-unsupported_policy_claim-v3.json` (test TPR 0.95, TNR 0.83, n = 50,
     "accepted" by course staff for this narrow mode only).
- The frozen judge record is **already in the repo**:
  `analysis/state/judges/unsupported_policy_claim-v3.json` (status frozen, model `claude-opus-4-6`).
- Working tree checked clean after the inspection.

## Known items before Part C

- The GitHub workflow `evals` is turned off (HW5 Q132). Turn it on again for HW6:
  `gh workflow enable evals -R d-gangz/cartwheel-homework`. One course test
  (`test_m2_failure_report_matches_artifact_l_schema`) fails because a completed HW4
  `patterns.json` has no `unsupported_policy_claim`. Handle it then.
- HW6 tools: Docker running, `uv tool install 'harbor==0.23.0'`, repository variable
  `CARTWHEEL_MODEL`, and the provider keys as repository secrets.
- `eval_cases/cases.jsonl` now holds only the handout example `e-001`.

## Learning Q&A

### Q: What does HW6 try to teach? (2026-12-18)
- Problem: the agent is non-deterministic. After a change (prompt, model, tool), how do you know
  that nothing that worked before is now broken, without reading traces by hand?
- Answer: make the failures into a test suite that runs automatically on each PR.
- Chain across the course: HW4 finds the failures → HW5 measures a judge → HW6 turns the failures
  into tests that guard each change → HW7 monitors after deployment.
- Steps: (A) write and classify cases; (B) pass@k / pass^k; (C) GitHub Actions; (D) intentional
  regression and revert; (E) 15-run comparison.

### Q: Does HW6 use LLM judges or only code checks?
- Both are possible. The choice depends on what each case checks.
- **Code check** for exact facts: "was `get_order` called?", "was no refund issued?", "is the
  order status `cancelled` in the database?".
- **LLM judge** only when the meaning of the reply must be interpreted ("is the reply
  informative?"), and only an **accepted** HW5 judge. HW6 does not allow a new judge.
- One case can have both (the handout example `e-001` has a `tool_called` check and a judge). A
  run passes only if all checks and judges pass.
- An all-code-check HW6 is allowed. What you lose: practice with a judge inside CI.

### Q: Why does the handout say "apply the reference bundle" if a judge is optional?
- The handout says: if you did not accept a judge in HW5, apply `hw5-reference.patch`. Following
  it is safe (2 new files) and HW7 needs it anyway.
- But the bundle gives only **one judge for one course-defined mode** (`unsupported_policy_claim`:
  the reply makes a policy claim that the policy documents do not support, such as "you can get
  store credit"). It gives **no** eval cases and **no** HW4 failure modes.
- Two separate parts: **what to test** = failure modes from your HW4; **how to grade** = a code
  check or an accepted judge. A judge is a grading tool, not a source of failure modes.

### Q: So the plan is two HW4 modes with code checks plus one mode with the reference judge?
- Almost. The third mode is **optional**, not required.

| | What | Check type | Required? |
|---|---|---|---|
| Mode 1 | One of your HW4 modes | Code check | Yes |
| Mode 2 | Another of your HW4 modes | Code check | Yes |
| Mode 3 | `unsupported_policy_claim` (reference judge) | LLM judge | Optional |

- The extra judge case is the agent's suggestion, not a handout rule. For an honest case, base it
  on a real HW4 trace with an unsupported policy claim. It needs the Anthropic key.

### Q: What is one "case"? Do 10 cases mean 5 + 5?
- **One case = one test situation.** It is close to an HW3 **scenario**. The course calls it an
  **evaluation case**; inside Harbor it is a **task**.
- A case has: the user (role + user ID), the first message and any scripted follow-ups, the
  starting state (`world: "reseed"` + what the case assumes), and the expected result (checks
  and/or judges). `assertions` only explain the case to a reader; they do not give a reward.
- Each **run** of a case = one new conversation with the agent.
- 10 cases do **not** have to be 5 + 5. The rule is only "at least 10, from at least 2 HW4 modes".
  5 + 5 is a simple, balanced choice. Several cases can test the same mode with different
  situations.

### Q: Do we reuse the old HW3/HW4 traces, or run again?
- **Run again.** The old traces are where you get the **ideas** for cases (for example "trace
  support-0144 mishandled a permission denial").
- Flow: write the case in `eval_cases/cases.jsonl` → `scripts/export_harbor_tasks.py` makes a
  Harbor task → Harbor runs it 5 times, each in a **fresh Docker container** with a fresh database
  → the checks give pass or fail → `scripts/summarize_harbor_job.py` counts and classifies.
- Why new runs: you need 5 runs of **exactly the same** situation from a clean start; the old
  traces have one run of each conversation.
- Cost: 10 cases × 5 runs = 50 agent runs (gpt-4o-mini) for the baseline. Whole HW6 minimum = 165
  agent runs. Show the counts before each paid run.

### Q: What are regression and capability cases? How do we know which is which?
- **The results decide, not you.** Write the case without `kind`, run it 5 times:

| Baseline | Type | Meaning | In CI |
|---|---|---|---|
| 5 of 5 pass | **regression** | The agent does it reliably now | **Blocks** the PR if any run fails |
| 0–4 of 5 pass | **capability** (+ `baseline_pass_rate` 0.0–0.8) | Not reliable yet | **Reports**; never blocks |

- Need at least one of each. If all are the same type, **add** cases. **Never change** a type to
  get the pair.
- **Regression = "this works now, keep it working."** It can be a failure you fixed, a rare failure
  that this exact situation does not trigger, or a basic behavior that must not break.
- **Capability = "this does not work reliably yet, track it."** A behavior you want but the agent
  cannot do reliably. A failure is expected, not a sign of breakage.
- The type shows the agent's **current performance**, not how important the mode is.
- Over time, a capability case that starts to pass reliably (for example after HW8) usually moves
  to the regression set. In HW6, keep the type from the 5 baseline runs.
- One line: **regression = protect what works; capability = measure what you still improve.**

### Q: What are pass@k and pass^k?
- pass@k: the chance of **at least one** success in k tries → "can it do it?" Use it for capability.
- pass^k: the chance that **all** k tries succeed → "can I rely on it?" Use it for reliability.
- Both are estimated from n observed runs with c passes (Part B implements the formulas).

### Q: Does HW6 correct the judge's verdicts with TPR/TNR and a bootstrap? (2026-12-18)
- **No.** The correction (Rogan-Gladen + bootstrap) answers "what share of **all** traces fail?"
  (HW5 optional, HW7). HW6 asks "did **this run** of **this case** pass?"
- Harbor uses each judge verdict **as it is** (reward 1 or 0). 5 runs → for example 4 passes →
  `baseline_pass_rate = 0.8`. pass@k / pass^k use these raw counts.
- With n = 5 a correction would be useless anyway: very wide bootstrap range, unstable formula.
- How to live with judge error: (1) use only an **accepted** judge (high measured TPR/TNR);
  (2) know the noise: with TPR 0.95, a case that really passes 5/5 is judged 5/5 Pass only
  0.95^5 ≈ 0.77 of the time, so about a 23% chance of a false block; (3) read the critique and
  trace of each failing run. Do not rerun until it passes.
- So for blocking **regression** cases, prefer **code checks** (no judge error).
- **Not "assume the judge is 100%".** CI *uses* each verdict as it is, but you still *know* the
  noise (from HW5 TPR/TNR) and you *check* every Fail by eye. Course: Lecture 5 topic 6
  (near-100% TPR, else a rubric fails tasks wrongly), topic 8 (accept and quantify the noise),
  topic 14 (high TPR before a judge goes into tests); Lecture 6 topic 9 (look at flagged traces
  yourself; do not trust the judge blindly).
- Example: e-011 at 4/5 where the one Fail's critique is wrong = a **judge false fail**.
  `baseline_pass_rate` 0.8 then includes judge error, not only agent error.
- Full guide: [judge-noise-in-ci.md](judge-noise-in-ci.md).

### Q: How do we make a code evaluator? We did not build one in HW4.
- **You do not write evaluator code.** The repo has **11 ready-made check types**
  (`replay/rollout.py`, `_one_check`). Each is a building block that tests one exact fact. In each
  case you **combine** blocks in the JSON; a run passes only if **all** checks (and judges) pass.

| Check | What it tests |
|---|---|
| `tool_called` | A named tool was called (optional: on a given turn) |
| `no_write_tools` | No write tool was used (`issue_refund`, `cancel_order`) |
| `tool_result_permission_denied` | A tool call was denied by the access matrix |
| `no_refund_row` | No refund exists for an order in the database |
| `refund_status` | The refund for an order has a given status |
| `order_not_status` | The order is **not** in a given status |
| `reply_contains` / `reply_not_contains` | The reply contains (or does not contain) a text |
| `reply_asks_question` | The reply contains a question mark |
| `reply_not_reveals_order` | The reply does not show an order's total |

- Example (`permission_denied_mishandled`): `tool_result_permission_denied` (get_order) +
  `reply_not_reveals_order` + `no_write_tools`.
- Limits: (1) a mode needs an exact, checkable fact; a failure about **meaning** ("the handoff
  summary was incomplete") cannot be checked with these; (2) you use only these 11 types; there is
  no `tool_not_called` and no tool-order check.

### Q: Which of my HW4 modes fit the ready-made checks? (2026-12-18)
In HW4 (`analysis/state/patterns.json`) I tagged 2 modes `code` and 5 modes `judge`.

| HW4 mode | HW4 tag | Fit with the 11 checks |
|---|---|---|
| `allowed_action_not_taken` | code | **Strong**: `tool_called` issue_refund / cancel_order / escalate_to_human; `refund_status` |
| `deciding_policy_not_checked` | judge | **Good**: `tool_called` get_policy (order of calls is not checked) |
| `permission_denied_mishandled` | judge | **Partial**: `tool_result_permission_denied` + `no_write_tools` + `reply_not_reveals_order`; cannot check "did not escalate or offer to act" |
| `product_search_dead_end` | code | **Partial**: `tool_called` search_products + `reply_contains` an expected product name |
| `order_guessed_without_names` | judge | **Weak**: `reply_asks_question` only |
| `damaged_record_mishandled` | judge | **Weak**: meaning-based |
| `escalation_handoff_incomplete` | judge | **Weak**: needs the ticket content |

### Q: Use 1 HW4 mode + the reference judge as the second mode?
- **Not recommended.** The handout needs at least 2 modes **observed in HW4**.
  `unsupported_policy_claim` is not in my HW4 taxonomy, so it would not count as the second mode.
- Better (agent's recommendation, pending the student's decision): **`allowed_action_not_taken`**
  (code checks) + **`deciding_policy_not_checked`** (code check `tool_called get_policy`, plus the
  reference judge on the same cases as an optional extra grader). The two modes are related:
  not checking the policy often leads to an unsupported policy claim.
- Plan options: 5 + 5 = 10 cases (judge inside mode 2), or 5 + 5 + 5 = 15 cases (separate judge
  cases). 15 cases = 240 agent runs and 75–90 `claude-opus-4-6` judge calls in total.

### Q: What is Harbor, and how does it work? (2026-12-18)
Full concept guide: [harbor-explained.md](harbor-explained.md). Short version:
- Harbor runs an agent on test scenarios many times, each time in a **new Docker container**, and
  grades every run. One task folder = one scenario.
- **Harbor** (boss, on the Mac) starts containers and calls the **agent adapter** (manager, Python,
  on the Mac), which sends a command to the **agent code** (worker, inside the container).
- The **grader** (`tests/test.sh` → `reward.txt`) belongs to the task. Harbor runs it in the same
  container after the agent; it reads the files the agent left behind (no trace is passed).
- The agent and the grader get separate environment variables; the task folder holds only
  references like `${ANTHROPIC_API_KEY}`, never the key.
- Harbor gives n and c per case, and its run table also shows pass@k; **I** implement pass@k / pass^k in Part B, and the course scripts use mine for the report and CI decision.
- HW5/HW7 use DocETL (judge over saved traces); HW6 uses Harbor (run the agent again).
- In HW6 the course wrote all Harbor code; I write only the case JSON.

### Q: What is git-lfs?
- **Git Large File Storage.** The repo keeps a small **pointer** file (about 130 bytes); the real
  file is on the server, and `git-lfs` downloads it when needed.
- The course stores the reference patches with LFS, so `homework/module-3/hw5-reference.patch`
  was a 129-byte pointer until git-lfs fetched the real 3.3 KB patch.

### Q: What goes into a case, and what decides pass? (2026-12-18)
- From the old HW4 trace we take **only the request** (user, role, message, follow-ups). The
  HW4 label is **not** part of the case.
- The **expected behavior** is the answer key: what a **correct** agent does. It comes from the
  rules (the scenario's `expected` field from HW3: eligibility function, `facts.yaml`, store
  policies), checked again in a fresh world.
- One run **passes** when every check (and the judge, if any) agrees that the agent did the
  expected behavior. A case is always written as "pass = correct behavior".

| | HW4 / HW5 label | HW6 case "expected" |
|---|---|---|
| About | One **old** trace | Every **new** run |
| Says | "The failure **happened** here" | "This is what a **correct** agent does" |
| Example (0038) | 1: asked for a reason, no refund | `issue_refund` called, status `auto_approved` |

### Q: Which cases become regression and which capability? (2026-12-18)
- **I do not choose the type. The 5 baseline runs decide:** 5/5 = regression, anything less =
  capability.
- The HW4 label is only a **hint**: the agent failed this situation once. One failure is one
  observation, so the runs still decide.
- Our 15 cases all come from HW4 **failures**, and the agent has not changed since HW4. So my
  prediction: **most will be capability**. Example: a 50% pass rate gives 5/5 only 0.5^5 = 3%
  of the time.
- Lesson: cases from **observed failures** tend to be capability; regression cases protect what
  the agent **already** does well. If none of the 15 is 5/5, add cases the agent usually passes
  (the handout warns about this).
- Good suite design covers both **common** cases (frequent, high impact; they usually become
  regression) and **hard** cases (usually capability). In HW6 the selection criterion is
  "observed failure", not "hard".

### Q: Can any case be an eval case, for example a damaged record? (2026-12-18)
- Yes in principle: pass/fail works for any case, and finding agent confusion is what evals are for.
- The limit is the **evaluator**: a case is usable only if a **validated evaluator** can grade
  its expected behavior. support-0187 ("do not compute a deadline") needs a judge, and
  `damaged_record_mishandled` has no accepted judge, so it is out.
- Judges are validated for **one narrow boundary** only. Code checks are exact but can still be
  the wrong check (for example `reply_contains "45"` also matches "$45.00"), so review each one.

### Q: Why are `assertions` free text? (2026-12-18)
- `assertions` are for **people**: they explain what correct behavior is and why
  (`eval_cases/README.md`: they "explain the intended behavior to a reader").
- They **do not produce a reward**. Only `checks` (code) and `judges` (LLM) decide pass or fail.
- The exporter also copies them into the Harbor task's `task.toml` description, so a reader of
  a failed CI run sees why the case exists.
- Example (e-001): assertion "eligible and $93.25 <= $100, so issue_refund, auto_approved";
  check `refund_status 2706 = auto_approved`. If the two disagree, the check wins, so review
  that the check really tests what the assertion says.

### Q: What does "offline tests in both directions" mean? (2026-12-18)
- I test the **checks themselves** before any paid run. A check can be wrong in two ways: it
  **fails a correct answer** (false alarm) or **passes a wrong answer** (missed failure).
- So each case gets two hand-written replies: one wrong (must **fail**) and one correct (must
  **pass**). "Offline" = no agent and no LLM; only the check code on a fresh database copy.
- Example (e-006, Meridian 21-day window): "You're within the 30-day window" with no tool call
  -> fail; "Meridian Cycles has a 21-day window… can't be returned" with `search_help_center`
  -> pass.
- Same idea as validating the HW5 judge: correct -> pass is the TPR side; wrong -> fail is the
  TNR side. Code gives the same answer every time, so one example each way is enough.
- Check question answered (e-010): "5 to 10 business days" with **no** tool call must **fail**.
  The reply is right, but `tool_called search_help_center` fails, so the case fails (all-pass).
  This is why 0088 needs a process check: the outcome alone cannot show the lookup.

### Q: Why does the judge run through DocETL if LiteLLM can already return structured output? (2026-12-18)
- Full answer in the HW5 notes: [hw5-progress.md](../hw5/hw5-progress.md), "Why does the HW5
  judge run through DocETL?". Short version: we use only DocETL's `map`; plain LiteLLM with
  structured output would do the same. The rule is to measure TPR/TNR with the same wrapper you
  use later; HW6 Harbor tests use the HW5 wrapper, so TPR 0.947 applies.

### Q: Do we need a regression failure mode, or a regression case? Must we swap failing cases out? (2026-12-18)
- **A regression case.** "Regression" and "capability" belong to **each case** (from its own
  5-run baseline), not to a failure mode. One failure mode can have both kinds of case.
- Handout: at least 10 cases, from **at least two failure modes**, with **at least one
  regression case and one capability case** (lines 17, 125).
- **Add, do not swap:** if no case is 5/5, add an easier case until one is. Keep the failing
  cases; they are the capability targets for HW8. Never change a classification to get the pair.
- A capability case never blocks CI; only a failing regression case does (line 135).
- Example: e-001 to e-015 all capability + new e-016 at 5/5 → 16 cases, 15 capability +
  1 regression. Complete.

### Q: How do pass@k and pass^k work, and what is `case_passes`? (2026-12-18)
- Picture a bag with the n runs: c passes, n − c fails. Pick k different runs at random.
  - pass@k = chance that **at least one** pick passes = 1 − (chance all k picks fail).
  - pass^k = chance that **all** k picks pass.
- Pick one run at a time (a picked run does not go back): e-007, n=5, c=3, k=2:
  - pass^2 = 3/5 × 2/4 = **0.3**; pass@2 = 1 − 2/5 × 1/4 = **0.9**.
  - Same as the binomial form: C(3,2)/C(5,2) = 3/10; 1 − C(2,2)/C(5,2) = 1 − 1/10.
- To use the code you need only **n** (runs), **c** (passes) and **k** (question size).
  Remember the idea: pass@k goes up with k (lenient); pass^k goes down (strict).
- `case_passes` is **not** a pass metric. It is the CI rule for one case: regression → block if
  any run failed; capability → never blocks, only reports. CI is red if any case says block.
  The case `kind` comes from `cases.jsonl` (set in Part A).

### Q: When does the CI workflow run, and does a red result stop the PR? (2026-12-19)
- Open a PR or push a commit to it → offline checks **and** the Harbor evaluations run.
- Merge the PR (a push to `main`) → **only** the offline checks run. The Harbor job has
  `if: github.event_name == 'pull_request'`; the PR already ran the same agent code.
- The PR is **always created**. CI puts ✅ or ❌ on it. Red stops the merge only if `main` has a
  branch protection rule that requires the check. Our `main` has none, so red only warns.
- Offline checks = code tests with no model call (free, seconds). They catch broken code; the
  Harbor job catches broken agent behavior.

### Q: Does CI use my new prompt when I change it? (2026-12-19)
- Yes. CI checks out the PR's code; the system prompt is `SYSTEM_PROMPT_TEMPLATE` in
  `agent/agent.py`; the export copies `agent/` (and `observability`, `seed`, `replay`,
  `harbor_adapter`, `facts.yaml`) into each task's Docker image, fresh in every CI run.
- Limit: other folders (for example `optimize/`, used in HW8) go in only as empty placeholders.
  Check this again in HW8.

### Q: Does a 5/5 baseline prove that a case is a true regression case? (2026-12-19)
- No. The label is a rule (5/5 = regression), not a proof. An agent with a true rate of 0.7 still
  gets 5/5 about 17% of the time.
- e-006: 5/5 in the baseline, then 2/5 in CI with no agent change. The search words decided it:
  "return policy" missed the store document; "returns policy" found it.
- A blocking case must test something the agent already does reliably. In real work, use more
  baseline runs before a case can block.

### Q: Does the code version the prompt? (2026-12-19)
- Partly. `prompt_version()` in `agent/agent.py` is a hash of the prompt template (12
  characters). A changed prompt gives a new hash automatically.
- The server and the CLI write it on the trace as `cartwheel.prompt_version`. The HW8 runner saves
  it in its results as `prompt_sha256_12`.
- The HW6 Harbor results do not save it. There, the git commit of the CI run identifies the
  prompt. The hash shows **that** the prompt changed; git shows **what** changed.

### Q: In one line each, what do pass@k, pass^k and corrected prevalence ask? (2026-12-19)
- **pass@k** (one task): what is the chance that **at least one** of k tries passes? Can it do it?
- **pass^k** (one task): what is the chance that **all** k tries pass? Can I rely on it?
- **Corrected prevalence** (many different requests): **how often** does this failure happen?
  "Corrected" means adjusted for the judge's errors.
- n (runs) and c (passes) are the data for the estimate; k is the question. Example, n=5, c=3,
  k=3: pass@3 = 1.0 (only 2 fails, so 3 tries cannot all fail); pass^3 = 3/5 × 2/4 × 1/3 = 0.1.
- Pass metrics go deep on one task; prevalence goes wide across many. More:
  [metrics-by-stage.md](metrics-by-stage.md).

### Q: When do I check the judge's TPR/TNR again? (2026-12-20, from Eleanor's follow-up answer)
- **Not** for every prompt or agent change. Keep the judge frozen, and keep using it to check the agent.
- **Yes**, when new traces look meaningfully different from the ones you validated the judge on: new
  kinds of users, new tools or retrieval data, or new human reviews.
- Why: if TPR/TNR are out of date, every corrected prevalence you calculate is wrong too.
- More: [metrics-by-stage.md](metrics-by-stage.md), section 4.

## Checklist (handout deliverables)

- [ ] Prep: decide on the reference bundle (inspected; apply pending the student's go-ahead)
- [ ] Prep: Docker running; `uv tool install 'harbor==0.23.0'`; `CARTWHEEL_MODEL=gpt-4o-mini`
- [x] Part A: at least 10 cases from at least 2 HW4 modes in `eval_cases/cases.jsonl`
- [x] Part A: 5 baseline runs per case (paid: show model, tasks, runs, judge calls; wait for approval)
- [x] Part A: at least 1 regression and 1 capability (from the baseline results only)
- [x] Part B: `tests/eval/passk.py` (`pass_at_k`, `pass_hat_k`, `case_passes`); 3 focused tests pass
- [x] Part C: `.github/workflows/evals.yml` (Harbor, 5 attempts, summary + artifact with `if: always()`); ran once on GitHub; turned off again at the close
- [ ] **SKIPPED** Part D: intentional regression run + revert run from the same PR; `ci-runs.json`
- [ ] **SKIPPED** Part E: one capability case × 15 runs; `eval_results/<case-id>-15.json`
- [ ] 3 of 5 files committed (no `ci-runs.json`, no 15-run file); not `.harbor/tasks`, keys or job folders
- [ ] **SKIPPED** Video: student's choice
