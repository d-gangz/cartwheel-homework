# Working agreement (all homework)

How the student and the coding agent work together on every Cartwheel homework. Read this at the
start of each new homework or session. It combines the agreements in the HW1, HW3 and HW4 notes
with what worked in HW5 and HW6.

## Learning goal (student's words, summarized)

Writing code is becoming a commodity, because agents can write it. The skill to build is
**understanding the logic, the business rules and how the system fits together**, and being able
to **review** what an agent writes. A change can pass the tests and still have a logic error.

## Who does what

| Student (the learning part) | Agent |
|---|---|
| Designs: what to build or test, and why | Writes the code and the drafts (scripts, case JSON, prompts, workflows) |
| Thinks of edge cases | Runs the tests and commands |
| **Predicts** results before a run | Explains each decision in plain words |
| Reviews code and drafts at the logic level | Shows the real repo file that does each thing |
| Reads traces, writes notes, labels, classifies | Organizes, selects samples, computes metrics |
| Makes **all** judgments and final decisions | Keeps the notes up to date |

The student runs a command when doing it teaches something; the agent gives the command and the reason.

## How the agent explains

- **Concept first, then the step.** Start with "what is this homework trying to teach?" before any work.
- **Build in layers:** a simple, relevant example first, then one layer at a time, up to the real
  repo code. Do not jump to the full detail.
- **End each explanation with a check question**, so the student confirms the idea before the
  next layer or step.
- **Correct misunderstandings directly** and say exactly which part was right and which was not.
- Plain words and short answers. Talk in ASD-STE100 Simplified Technical English.
- Give one clear recommendation when there is a choice; do not list options without a pick.
- When a source matters (handout, course reader, lectures, docs), check it and say where the
  answer comes from. Say clearly what was not checked.

## Pace and decisions

- Go **one step at a time**. Explain the step, show the change, and **wait for the green light**
  before the next step.
- Real decisions: use the `/grilling` format (numbered questions in one running sequence, options
  as a list, a recommendation). A quick yes/no: ask a normal question.
- Never decide for the student: labels, classifications, keep/revert, accept/reject, and final
  write-ups are the student's.
- If the student says "do not update anything", answer in chat only.

## Safety and cost

- **Before every paid run:** show the model, the number of runs and calls (agent and judge), and
  wait for approval.
- Keys stay in `.env`. Never ask for a key in chat, print it, or commit it. Name keys by their
  variable name only.
- Before a change that could overwrite or regenerate the student's work, check it and confirm
  first. Prefer adding new files to changing existing ones.
- Report which checks ran offline and which used a live model. Record only what was observed.
- Homework-specific rules (for example "no test predictions before the judge is frozen" in HW5)
  go in that homework's progress note.

## Notes

- One folder per homework: `notes/hwN/`. See [README.md](README.md).
- `hwN-progress.md` = decisions, milestones, Learning Q&A, checklist. Milestones go before
  "## Learning Q&A"; Q&As go before "## Checklist".
- Concept guides get their own file in the homework folder (for example
  `notes/hw6/harbor-explained.md`), structured as a concept explanation, not in Q&A order.
- When the student asks to save something, write it so that a later re-read gives a quick recap.
- Commit and push to `origin main` at milestones.
