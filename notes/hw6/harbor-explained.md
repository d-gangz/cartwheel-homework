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
