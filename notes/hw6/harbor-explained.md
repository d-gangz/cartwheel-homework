# Harbor explained (HW6)

A concept guide to Harbor, written from the questions I asked while preparing HW6. Read it from
top to bottom: each section builds on the one before it. Sources are at the end.

## 1. Harbor in one paragraph

Harbor is a tool that **runs an agent on test scenarios, many times, each time in a clean
sandbox, and grades every run**. The Harbor docs call it "a framework for running any agent with
any model on any task in any sandbox in parallel". It is the agent-eval version of a test runner
(like pytest for normal code). Public benchmarks such as Terminal-Bench and SWE-Bench Verified
use it.

## 2. The big picture: two places and three roles

Everything happens in two places:

```
YOUR MAC or a CI machine (the host)                          DOCKER CONTAINER (a new one for every run)
───────────────────                          ──────────────────────────────────────────
harbor run …            ─── commands ───►    /app/   ← the agent code (copied in by the Dockerfile)
the agent adapter                            /tests/ ← the grader files
(Python, on the host)                        /logs/verifier/reward.txt ← the result
```

A container is like a **small, separate Linux computer** with its own files and folders.

Three roles work together:

| Role | Where it runs | Job |
|---|---|---|
| **Harbor** (the boss) | Your Mac | Finds the tasks, starts the containers, calls the adapter, runs the grader, saves the results |
| **Agent adapter** (the manager) | Your Mac | Called by Harbor once per run. Tells the container "start the agent now", with the model and the keys it needs |
| **Agent code** (the worker) | Inside the container | Does the actual work: the LLM loop with tool calls, over one or many turns |

The **grader** is a script that belongs to the task. Harbor runs it inside the container after
the agent finishes.

## 3. Words you need

| Word | Meaning |
|---|---|
| **Task** | One folder = **one test scenario**. It holds the instruction, the environment and the grader |
| **Trial** | One run of one task (one attempt) |
| **Job** | One `harbor run`: all the trials it starts (tasks × attempts) |
| **Image** | The template built from a task's Dockerfile |
| **Container** | One running copy of an image. A new container for every trial |
| **Reward** | The number the grader writes: 1 = pass, 0 = fail (other values are possible) |
| **Dataset** | A set of tasks, for example a benchmark |

## 4. Inside a task folder (one scenario)

```
order-status-55/              ← one task = one scenario
├── instruction.md            ← the scenario text (for a support agent: the user's messages)
├── task.toml                 ← settings: name, timeouts, grader environment variables, network
├── environment/
│   └── Dockerfile            ← how to build the sandbox (and usually: copy the agent code in)
└── tests/
    └── test.sh               ← the grader (fixed entry point)
```

- **One task = one scenario**, not one grader. One task can have several graders inside `tests/`
  (for example 3 code checks + 1 judge). They are combined into **one reward** for each run.
- **The model is not in the task.** You choose it on the command line with `-m`.
- **Every task has its own Dockerfile, so its own image.** Different tasks can need different
  worlds (for example a Python project and a Node project).
- **Images are built in layers, and Docker reuses layers that did not change.** If many tasks
  share the same Dockerfile lines, the slow layers (installing dependencies) are built once and
  reused. Only the small, different layers are built per task.
- **One image, many containers:** with `--n-attempts 5`, one image gives 5 fresh containers.

## 5. The agent side: agent code and agent adapter

**Agent code** = your agent program (for example an OpenAI Agents SDK or Claude Agent SDK app).
It runs **inside** the container.

**Agent adapter** = a small **Python** class on your Mac (a subclass of Harbor's `BaseAgent`, with
`setup()` and `run()`). You choose it with `-a module:Class`. It does **not** live in the task
folder.

The adapter only sends **commands** into the container (for example
`python my_agent.py --model gpt-4o-mini`). It can also copy files in or out. So the agent code
must **already be in the container**. There are two usual ways to get it there:

| Way | How | Example |
|---|---|---|
| In the Dockerfile | `COPY` the agent code when the image is built | Cartwheel (its `setup()` does nothing) |
| In the adapter's `setup()` | Harbor calls `setup()` before `run()`; it installs the agent | Usually the preset adapters (Claude Code, Codex) |

- **Preset adapters** exist for popular agents. For your own agent, you write a **custom adapter**.
- **Any language:** Harbor and the adapter are Python, but the command can start any program, for
  example `node my_agent.js` for a TypeScript agent.
- **Not single-turn only:** Harbor does not call the LLM. It waits until the agent program ends.
  Inside, the agent can make many LLM calls and tool calls. For a conversation with several user
  turns, the task holds the user's messages as a script, and the agent program sends them in order.

## 6. The grader side

- **Fixed entry and output.** The task format requires the grader to be `tests/test.sh`, and the
  result to be written to `/logs/verifier/reward.txt`. That is why Harbor can start every grader
  the same way, with no adapter.
- **Free middle.** Inside `test.sh` you can run anything: a shell check, unit tests, database
  queries, an LLM judge, even an agent as the judge. Harbor's **Reward Kit** helps here: you
  declare criteria in TOML and it writes the reward.
- **Harbor does not pass the trace to the grader.** The grader runs later in the **same
  container** and reads what the agent **left behind in files**. So the two sides need a
  **contract** on file paths:
  - the agent side writes its evidence (for example `/app/result.json`, with the transcript and
    tool calls), and the database it changed stays in the container;
  - the grader reads exactly those paths.
  If one side changes a path, the grader finds nothing.

**Why the grader needs no adapter but the agent does:**

| | Grader | Agent |
|---|---|---|
| Belongs to | **One task** (it defines the test) | **What you test** (shared by all tasks) |
| Written | Once per task, inside the task folder | Once per agent, outside the tasks |
| Swapped? | No | Yes: compare agents or models on the same tasks |

If the agent's start-up code were inside every task, changing the agent would mean editing every
task. With the adapter outside, the same tasks work with any agent.

## 7. One trial, step by step

Mini example (not Cartwheel): a small support agent with one tool, `get_order`, on a SQLite
database. Scenario: "Customer 7 asks: where is my order 55?" Expected: the agent calls
`get_order` and says the order is "shipped".

| Step | What happens | Who |
|---|---|---|
| 1 | Build the image (once) and start a **new container** | Harbor |
| 2 | Call `MyAgent.setup()`, then `MyAgent.run(instruction, …)` | Harbor → adapter |
| 3 | Run `python seed.py` → a fresh `/app/shop.db` (order 55 = shipped, owned by customer 7) | Adapter → container |
| 4 | Run `python my_agent.py …` → LLM → `get_order(55)` → LLM → reply. Write the transcript to `/app/result.json` | Agent code |
| 5 | Run `tests/test.sh`: read `/app/result.json`. Was `get_order` called? Does the reply say "shipped"? Write `1` or `0` | Harbor → grader |
| 6 | Read the reward, save the logs, **remove the container** | Harbor |

Then the next trial starts again at step 1 with a **new** container. This is why runs cannot
affect each other: if run 1 changes the database, run 2 never sees that change.

## 8. A job: many tasks × many attempts

```
harbor run -p tasks/ -a my_adapter:MyAgent -m gpt-4o-mini --n-attempts 5
   │
   for each task (scenario) × each attempt  ← one trial each, in parallel
       new container → adapter runs the agent → grader → reward → remove container
   │
   job folder with every trial's result and logs
```

Example: 15 tasks × 5 attempts = **75 trials**, 75 containers.

**Running different agents on different scenarios:** the agent is still not part of a scenario.
You choose it per job. For example, run one job with `--include-task-name "refund-*"` and a
Claude adapter, and another job with `--include-task-name "policy-*"` and an OpenAI adapter.
(The docs also say one job can combine several agents and models.) The most common use is the
opposite: the **same tasks** with **different agents or models**, to compare them.

## 9. Where Harbor runs: your Mac and CI

Harbor is a normal **command-line program**. It runs on **whatever computer you install it on**,
and it starts the containers with **that computer's Docker**. So "local" means "local to the
machine that runs Harbor". The "host" in section 2 is that machine.

**In GitHub Actions (HW6 Part C):**
1. You push to a pull request.
2. GitHub starts a **temporary Linux virtual machine** (a "runner") on GitHub's servers.
3. The workflow file (`.github/workflows/evals.yml`) tells that machine to: get the repo code,
   install `harbor==0.23.0`, generate the task folders, run `harbor run … -e docker
   --n-attempts 5` (the runner has Docker, so the containers start on that GitHub machine), run
   the summary script, and upload the job folder as a workflow **artifact**.
4. When the job ends, GitHub **deletes the machine**.

| | On your Mac | In CI |
|---|---|---|
| Machine | Your Mac | A temporary GitHub Linux machine |
| Docker | Docker Desktop | Docker on the runner |
| Keys | `.env` | Repository **secrets** (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`) |
| Model | `export CARTWHEEL_MODEL=…` | Repository **variable** `CARTWHEEL_MODEL` |
| Results | `.harbor/jobs/` | Uploaded as a workflow artifact |

- The command and the task folders are the same in both places. That is the "same environment
  on the Mac and in CI" benefit of the Docker image.
- The runner starts **empty** each time, with no Docker layer cache from your Mac, so CI builds
  the image again on every run. Slower, but normal.
- Cost: the API calls cost the same as locally. GitHub Actions minutes are free for public repos
  and have a free monthly quota for private repos.
- Harbor can also send containers to cloud sandboxes (for example Daytona or Modal). HW6 uses
  Docker on the runner.

## 10. Environment variables and secrets

The agent and the grader get their environment variables **separately**:

| | Agent | Grader |
|---|---|---|
| Started by | The adapter | Harbor itself |
| Variables from | The adapter (from your host: `--env-file .env`, or GitHub secrets in CI) | `task.toml`, section `[verifier.env]` |
| HW6 example | Only the model's key (`OPENAI_API_KEY`) + `CARTWHEEL_MODEL` | Only the judge's key (`ANTHROPIC_API_KEY`) |

- **The task folder holds no secrets.** `[verifier.env]` contains a **reference**, not the key:
  `ANTHROPIC_API_KEY = "${ANTHROPIC_API_KEY}"` means "take the value of this variable from where
  Harbor runs". On your Mac it comes from `.env`; in GitHub Actions it comes from the repository
  secrets. So the same task works in both places, and it is safe to share.
- **Variables belong to each process, not to the whole container.** The agent's command runs with
  only its variables. After it ends, Harbor runs the grader with only the grader's variables.
  The **files** are shared on purpose (that is how the grader reads the output); the **secrets**
  are not.
- **Why separate (least privilege):** the agent is the thing under test. An agent with tool or
  shell access can read its environment. If the judge's key were there, a buggy or tricked agent
  could leak it, or even call the judge itself.

## 11. When something goes wrong

Harbor classifies each error with three flags: retry or not, grade or not, and whether the
reward is valid.

- **Infrastructure error** (for example the image failed to build): not graded. Not the agent's fault.
- **Agent error** (for example the agent timed out): graded as the agent's result.
- **Invalid rewards** are left out of the average. Retries are off by default.

A simple script often counts an infrastructure error as an agent failure by mistake.

## 12. What Harbor computes, and what it does not

- Harbor **runs the attempts** (`--n-attempts`) and **saves every reward**. That gives you, for
  each task, **n** (runs observed) and **c** (passes).
- Harbor's own run table **also shows pass@k** (seen in the first pilot: pass@2, pass@4, pass@5).
  It does **not** show pass^k or the CI decision. In HW6 you implement pass@k and pass^k in
  Part B (`tests/eval/passk.py`), and the course scripts read Harbor's results and call your
  functions for the report and the CI decision:

```
Harbor            → 5 trials per case, reward 1/0 each
summary script    → counts n = 5, c = 3 per case
your passk.py     → pass@k, pass^k, CI decision
```

## 13. Why Harbor instead of our own script

| Problem | Own simple script | Harbor |
|---|---|---|
| State leaks (the agent writes to a database) | Reset the database by hand each run | New container + fresh world per trial |
| Infrastructure error vs agent failure | Often counted as a fail | Classified separately |
| Same environment on the Mac and in CI | "Works on my Mac" problems | Same Docker image in both |
| Grading code | Mixed into the run script | Separate grader with a fixed entry point |
| Records | Design your own logging | Standard job folder |
| Many attempts, in parallel | Write it yourself | Built in |

- **A standard format scales.** A task is a self-contained, versioned folder. The same tasks run
  with another agent or model (`-a` / `-m`) or in another sandbox (local Docker, cloud sandboxes
  such as Daytona or Modal, or Harbor Hub) without changes. The skills carry over to other projects.
- **Honest view:** for a small, read-only agent, a script is enough. Harbor pays off when the
  agent **changes state**, when **CI must be trusted**, and when the number of cases, agents or
  models grows.
- One line: a script answers "can I run it 5 times?"; Harbor answers "are the 5 runs independent,
  repeatable and recorded the same way on my Mac and in CI?"

## 14. Harbor vs DocETL (why HW5 and HW7 do not use Harbor)

| | HW5 and HW7 | HW6 |
|---|---|---|
| What runs | **Only a judge**, on traces that are **already saved** | **The agent**, again and again, plus the graders |
| State changes | None (reading text) | Yes (refunds, cancels in a database) |
| Tool | **DocETL**: one LLM prompt over many records, in a batch | **Harbor**: agents in isolated containers |

Rule of thumb: grading **existing** traces → a batch tool (DocETL). **Running the agent** to make
new traces in a clean, repeatable world → Harbor.

They also work together: in HW6 a judge-graded case runs the frozen HW5 judge through the **same
DocETL prompt wrapper and Pass/Fail parser** inside the Harbor grader.

## 15. Harbor in HW6: what the course wrote, and what I write

The course already wrote every piece of Harbor code. **I write only the case JSON** in
`eval_cases/cases.jsonl`.

| Piece | Mini example | Cartwheel HW6 (already written) |
|---|---|---|
| Task generator | (by hand) | `scripts/export_harbor_tasks.py` → `harbor_adapter/export.py`: one task folder per case |
| Agent adapter (host) | `my_adapter.py` | `harbor_adapter/agent.py` (`CartwheelAgent`) |
| Seed + run the agent (container) | `seed.py`, `my_agent.py` | `harbor_adapter/runtime.py` → `replay/rollout.py` (`fresh_world` seeds a fresh world; `run_case` sends the message and follow-ups) |
| Evidence files | `/app/result.json` | `/app/cartwheel-result.json` (transcript + retrieved policy docs) and `/app/data/cartwheel.db` |
| Grader | `test.sh` | `test.sh` → Reward Kit → `checks.py` (the 11 check types) + `judge_<mode>.py` |
| Reward rule | (one check) | `reward.toml`: **`all-pass`**: every check and judge must pass |
| Count + classify | — | `scripts/summarize_harbor_job.py` (uses my `passk.py`) |

Files the generator makes for each case (in `.harbor/tasks/<case-id>/`, never edited or committed):
`task.toml`, `instruction.md`, `environment/Dockerfile`, `environment/cartwheel/case.json`,
`tests/checks.py`, `tests/judge_<mode>.py` (one per judge), `tests/reward.toml`, `tests/test.sh`.

- All 15 Dockerfiles are the same, except for the case file copied in near the end. So the slow
  dependency layer is built once and reused.
- The Cartwheel adapter reads the scenario from `/app/case.json`; `instruction.md` holds the
  same text for a person to read.
- Judges in HW6 are the **frozen** HW5 judges, copied exactly (prompt, model, input, parser).
  Their verdicts are used as they are; there is no TPR/TNR correction in HW6.

Commands (from the handout):

```bash
uv tool install 'harbor==0.23.0'
uv run python scripts/export_harbor_tasks.py --baseline --case e-001
PYTHONPATH="$PWD" harbor run --env-file .env -p .harbor/tasks \
  -a harbor_adapter.agent:CartwheelAgent -m "$CARTWHEEL_MODEL" -e docker \
  --n-attempts 5 --job-name hw6-baseline-e-001 --jobs-dir .harbor/jobs
uv run python scripts/summarize_harbor_job.py .harbor/jobs/hw6-baseline-e-001 \
  --expected-attempts 5 --classify
```

## Sources and limits

- Harbor docs (docs.harborframework.com): home, core concepts, tasks overview, error
  classification, run a job, Reward Kit (judge criteria, motivation and design).
- HW6 handout (`homework/module-3/hw6.md`) and the repo code (`harbor_adapter/agent.py`,
  `export.py`, `runtime.py`, `replay/rollout.py`).
- Not read: the docs pages on sandboxes, the verifier, configs and the results layout. The
  details about one new container per trial come from the handout and the repo code. That preset
  adapters install their agent in `setup()` is the usual pattern, not checked in the docs.
