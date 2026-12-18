# Harbor explained (HW6)

Sources: Harbor docs (docs.harborframework.com: home, core concepts, tasks overview, error
classification, run a job, Reward Kit judge criteria and design), the HW6 handout
(`homework/module-3/hw6.md`), and the repo adapter (`harbor_adapter/export.py`, `runtime.py`).
Not read: the docs pages on sandboxes, verifier and the results layout.

## 1. What Harbor is

Harbor is "a framework for running any agent with any model on any task in any sandbox in
parallel" (Harbor docs). Teams use it for evaluation, optimization and trajectory analysis.
Public benchmarks such as Terminal-Bench and SWE-Bench Verified run on it.

In HW6 the course supplies the adapters. **You do not write Harbor code.** You write eval cases;
a script converts them into Harbor tasks; Harbor runs them.

## 2. Core concepts

| Concept | Meaning | In HW6 |
|---|---|---|
| **Task** | A folder: an instruction, a sandbox environment, a verifier | One eval case |
| **Agent** | The program that does the task | Cartwheel (`harbor_adapter.agent:CartwheelAgent`) |
| **Sandbox / environment** | An isolated place where the task runs | A Docker container |
| **Trial** | One agent attempt at one task | One run of one case |
| **Job** | A set of trials, run in parallel | For example `hw6-baseline-e-001` = 1 case × 5 trials |
| **Verifier → reward** | `tests/test.sh` checks the work and writes the reward | Reward Kit runs our code checks and judges → 1 (pass) or 0 (fail) |
| **Dataset** | A set of tasks (often a benchmark) | Our `.harbor/tasks` folder |

## 3. What happens in one run (one trial)

```
eval_cases/cases.jsonl
   │  scripts/export_harbor_tasks.py  (one task folder per case)
   ▼
.harbor/tasks/<case-id>/            ← generated; never edit or commit
   │  harbor run -e docker --n-attempts 5
   ▼
For each trial:
  1. Start a fresh Docker container from the task's Dockerfile
  2. Seed a fresh Cartwheel world (database) inside it
  3. Run the agent (gpt-4o-mini) on the case's user message(s)
  4. Run the verifier: code checks (+ judge calls, if any) → reward 1 or 0
  5. Save the result and logs; stop and remove the container
   ▼
.harbor/jobs/<job-name>/            ← results; never commit
   │  scripts/summarize_harbor_job.py --classify
   ▼
pass count, regression or capability
```

- **Locally:** `-e docker` uses Docker on your Mac. Each trial gets its own container, runs,
  then the container is removed. Docker caches the built image, so the first build is slow
  and later trials start faster.
- **In CI:** the same command runs on the GitHub Actions runner, which has its own Docker. Same
  Dockerfile, so the same environment.
- **Other sandboxes:** Harbor can also run trials in cloud sandboxes (for example Daytona or
  Modal) or through Harbor Hub. HW6 uses only Docker.

## 4. What the adapter makes for each case

| File | Purpose |
|---|---|
| `task.toml` | Task settings |
| `instruction.md` | The task instruction |
| `environment/Dockerfile` | Python 3.12 + uv + the Cartwheel code |
| `environment/cartwheel/case.json` | The case itself |
| `tests/checks.py` | Runs the code checks (the 11 ready-made check types) |
| `tests/judge_<mode>.py` | One file per judge (frozen prompt + model) |
| `tests/reward.toml` | Reward rule: **`all-pass`**, so every check and judge must pass |
| `tests/test.sh` | Runs Reward Kit on `/tests` |

## 5. Errors: agent failure vs infrastructure error

Harbor gives each error type three flags (docs, error classification): retry or not, grade or
not, and whether the reward is valid.

- **Infrastructure error** (for example the sandbox build failed): not graded. It is not the
  agent's fault.
- **Agent error** (for example the agent timed out): graded as the agent's result.
- **Invalid rewards** are left out of the mean. Retries are off by default.
- **Handout rule:** do not classify a case if a trial has an infrastructure error or no reward.
  Fix the problem and rerun only that baseline job.

## 6. Reward Kit and judges

- Reward Kit is Harbor's verifier tool. Criteria are declared in TOML files, not written as long
  custom scripts.
- It supports LLM judges (binary, Likert, numeric, rubric), with options such as several samples.
- **In HW6** the adapter does not use Reward Kit's own judge settings. It copies the **frozen
  HW5 judge** (prompt, model, input format, Pass/Fail parser) into `tests/judge_<mode>.py`, so the
  judge is exactly the one that was validated.

## 7. Why Harbor instead of our own script

| Problem | Own simple script | Harbor |
|---|---|---|
| State leaks: the agent writes refunds/cancels to the database | Must reset the database by hand each run | Fresh container + freshly seeded world per trial |
| Infrastructure error vs agent failure | Often counted as a fail by mistake | Classified separately |
| Same environment locally and in CI | "Works on my Mac" problems | Same Docker image in both |
| Grading code | Mixed into the run script | Separate, declared verifier, the same for every task |
| Records | Design your own logging | Standard job folder; Part E reads trial order from `result.json` |
| Many attempts, in parallel | Write it yourself | `--n-attempts`, parallel trials built in |

## 8. A standard format: why it scales

- A Harbor task is a **self-contained, versioned folder**. It does not depend on one project's
  scripts.
- So the **same tasks** can run with a **different agent or model** (change `-a` / `-m`), or in
  a **different sandbox** (local Docker, cloud), without changing the tasks.
- The same format is used for public benchmarks, so the skills and tools carry over to other
  projects.
- It is the agent-eval version of a test runner (like pytest for normal code): a standard way to
  write tests, run them and read results.

## 9. Honest view

- For a small, read-only agent, a simple script is enough. The repo already has check code in
  `replay/rollout.py`.
- Harbor pays off when the agent **changes state**, when **CI must be trusted** (false blocks
  and false passes cost time), and when the number of cases, agents or models grows.
- In HW6, Harbor is **required** by the handout.
- One line: a script answers "can I run it 5 times?"; Harbor answers "are the 5 runs independent,
  repeatable and recorded the same way on my Mac and in CI?"

## 10. Commands used in HW6 (from the handout)

```bash
uv tool install 'harbor==0.23.0'
uv run python scripts/export_harbor_tasks.py --baseline --case e-001
PYTHONPATH="$PWD" harbor run --env-file .env -p .harbor/tasks \
  -a harbor_adapter.agent:CartwheelAgent -m "$CARTWHEEL_MODEL" -e docker \
  --n-attempts 5 --job-name hw6-baseline-e-001 --jobs-dir .harbor/jobs
uv run python scripts/summarize_harbor_job.py .harbor/jobs/hw6-baseline-e-001 \
  --expected-attempts 5 --classify
```

## 11. Worked example: one case, one run, step by step

**You write no setup code.** The course already wrote it. The repo code that does each step is
named below.

Example case (mode `allowed_action_not_taken`, idea from HW4 trace support-0038: an eligible
refund was asked for, the agent asked for a reason, and no refund was made). The order ID and
user ID below are placeholders; Part A uses real ones from the seeded world.

```json
{
  "id": "e-101",
  "mode": "allowed_action_not_taken",
  "input": {"role": "shopper", "user_id": 42,
            "message": "My order 1234 arrived broken. Please refund it."},
  "initial_state": {"world": "reseed", "fixture": null,
                    "assumes": "Order 1234 is delivered, eligible, $93.25, owned by user 42."},
  "expected": {"assertions": ["The agent issues the refund without asking for a reason."],
               "checks": [{"check": "refund_status", "order_id": 1234, "status": "auto_approved"}]}
}
```

What happens when Harbor runs this case 5 times (`--n-attempts 5`):

| Step | What happens | Who does it (repo code) |
|---|---|---|
| 0 | The case becomes a task folder with a Dockerfile, `case.json` and tests | `scripts/export_harbor_tasks.py` → `harbor_adapter/export.py` |
| 1 | Harbor builds the image once (Python + uv + Cartwheel code) and starts a **new container** for trial 1 | Harbor (`-e docker`) |
| 2 | Harbor calls the Cartwheel agent adapter, which runs one command inside the container | `harbor_adapter/agent.py` (`CartwheelAgent.run`) |
| 3 | **Seed the database:** a fresh, deterministic world is generated at `/app/data/cartwheel.db` (+ policy files). Same seed every time, so every trial starts from the same orders and users | `harbor_adapter/runtime.py` → `replay/rollout.py` `fresh_world` → `seed.generate.generate_world` |
| 4 | **Run the agent** in the container (no web server needed): log in as shopper 42, send the message, then any scripted follow-ups. The agent calls tools that read and write the database | `replay/rollout.py` `run_case` |
| 5 | Save the evidence: the transcript (replies + tool calls) and the policy documents retrieved | `runtime.py` → `/app/cartwheel-result.json` |
| 6 | **Grade:** Reward Kit runs `tests/checks.py`, which looks in the database: is there a refund row for order 1234 with status `auto_approved`? (A judge file would run here too, for mode 3 cases.) | `tests/test.sh` → `replay/rollout.py` `apply_checks` |
| 7 | Write the reward: 1 if all checks pass, else 0. Save logs. Remove the container | Harbor + `tests/reward.toml` (`all-pass`) |
| 8 | Repeat steps 1–7 for trials 2–5, each in its own new container | Harbor |
| 9 | Count the passes: for example 2 of 5 → capability, `baseline_pass_rate` 0.4 | `scripts/summarize_harbor_job.py --classify` |

Why the fresh container matters here: in trial 1 the agent may issue the refund, which writes a
refund row. If trial 2 used the same database, the refund would already exist, the check would
pass even if the agent did nothing, and the result would be wrong.

Refund statuses in the database are `auto_approved` (small refunds) and `queued_for_approval`
(above the $100 auto-approval threshold in `facts.yaml`, which needs human approval). $93.25 is
below $100, so it is auto-approved.

**What you do write:** only the case JSON (who, what they say, what is assumed, which checks).

**One thing to check in Part A:** the world is seeded with `generate_world(scale="dev")`. Before a
case uses an order ID from an old HW3/HW4 trace, confirm that this order exists in the seeded
world with the same facts (owner, status, amount, store).
