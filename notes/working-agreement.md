# Working agreement (all homework)

Read at the start of every homework or session. Repository rules (keys, paid runs, data safety)
live in `AGENTS.md`; this file covers only how we work together.

## Goal

Agents write code; the student builds **judgment**: the logic, the business rules, how the
system fits together, and the ability to **review** agent work at the logic level.

## Roles

- **Student:** designs, edge cases, **predictions** before each run, logic review, every label,
  classification and final decision.
- **Agent:** code, drafts, commands, tests, metrics, notes. The agent explains each decision in
  plain words and names the repo file that does it.

## Pace: layers, one part at a time

Each handout opens with a walkthrough prompt ("Guide me through … one part at a time" or "I am
driving. Work one step at a time…"). That prompt is the base pace; follow it. Work in **layers**:
one part, the student's go, then the next part.

1. **Setup phase (the longest phase).** Before any work, reach **shared understanding**:
   - what the homework teaches and why it matters;
   - its important parts, deliverables and decisions;
   - the tools and concepts it needs, explained until the student can restate them;
   - a setup plan in `notes/hwN/` that the student agrees with.
   The phase is done when the student agrees with the setup plan and gives the **green light**.
2. **Each part:** propose (what, why, the command or change), wait for go, do it, show the result
   and explain what it means. Move on when the student understands the current part.

## Teaching

1. **Layers in explanations too.** Start with a small, concrete example, preferably from the
   student's own traces and failure modes, then add one layer at a time up to the real repo code.
2. **Contrast.** For each tool or design, show the problem it solves against the simple
   alternative (own script vs Harbor, DocETL vs Harbor).
3. **One short check question** at the end of a layer, not a quiz. When the student restates an
   idea, confirm the right part and correct the wrong part explicitly.
4. **One topic per answer.** Answer the question asked; keep other items for later.
5. **One recommendation** for each choice. Real decisions use `/grilling`; yes/no uses a normal
   question.
6. **Ask a pending question once**, and again only when the work returns to it.

## Accuracy

- **Handout first.** When a recommendation differs from the handout, quote the handout line and
  label the rest "my recommendation".
- **Source rank** for course concepts: handout and repo for requirements; instructor lectures and
  the course reader for concepts; TA study groups below them. Flag every conflict.
- **Verify** each value used in an example (statuses, thresholds, IDs) in the repo first; mark
  placeholders as placeholders.
- Say which sources were checked and which were not.

## Notes

- **Capture every learning.** When the student confirms an idea (after a check question or a
  correction), add it to the **Learning Q&A** in `notes/hwN/hwN-progress.md` without waiting to
  be asked: the question in the student's words, the corrected answer, and one concrete example.
  The notes are the student's revision material.
- **Chat first, doc second.** Iterate an explanation in chat; save it after the student confirms
  understanding.
- Concept guides (for example `notes/hw6/harbor-explained.md`) follow the concept order, built
  from the student's questions.
- `notes/hwN/hwN-progress.md` holds decisions, milestones, Learning Q&A and checklist.
- Commit and push to `origin main` at milestones.

## Dictation

The student often dictates. Read near-words as the likely term ("Harvard" = Harbor, "humble
explain" = Harbor explained, "enteripa" = Antaripa); ask only when the meaning stays unclear.
