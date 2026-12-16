# Interface comparison (HW4 Part A)

Review app: `analysis/review_app/` (data.py, context.py, server.py, index.html). Start it with
`uv run --env-file .env python -m analysis.review_app.server` and open http://localhost:8030.
Reference interface: `analysis/ui/index.html` with `analysis/server.py`.

## What made the standard Langfuse view slow or unreliable

Observed on support-0083, 0099, 0132, 0147, 0178, 0188, 0225 and 0233 before the build:

- Cartwheel makes one trace per user turn, and the Langfuse session field is empty, so a multi-turn
  conversation is split into separate traces. A follow-up turn appears without the tool calls from
  the earlier turn.
- The Cartwheel attributes (role, user id, prompt version, scenario id) are deep in the metadata.
- There is no context to judge correctness: no scenario, no order record, no policy, no answer key.
- Wrapper spans (session_message, Agent Workflow) and the graph view add noise. Only the agent
  level matters: the query, the model text between tool calls, the tool calls and the reply.

## One design retained from the reference interface

**AI suggestions are kept apart from human annotations and need an explicit decision.** As in the
reference, a suggestion is its own card with Accept / Reject, stored in `analysis/state/suggestions.json`,
never in `annotations.json`. A reject needs a reason. I kept this because the agent's suggestions are
hypotheses, not labels: in batch 3 I accepted 13 and rejected 12 of 25 suggestions, and search J had
1 rejection (support-0217: the user only asked a question, so no refund was due). The app also hides
a suggestion until I save my own open code for that conversation, so the suggestion cannot steer my
first reading.

## One design changed after inspecting the traces

**One conversation, one flat timeline, with notes anchored to a named field.** The reference shows
one trace at a time with its span tree. After seeing the traces, I changed this to:

1. Turns grouped by `cartwheel.session_id` and shown in order. Each turn is one flat list: user
   message -> model text (styled as thinking) -> tool call and result side by side as key-value
   tables -> reply. No wrapper spans and no graph; latency and tokens sit in the turn header.
2. A context panel beside the conversation: the caller's role and its permission rows (SPEC
   section 3), the order record at run time, and the answer key behind a "Show answer key" button,
   so I read first and check after. Values the agent never saw are shown in gray italics, so I do
   not judge the agent on facts it did not have.
3. A note is anchored to a field path such as `t0.i2.out:orders[0].product_id`, not a row number,
   and it saves the whole block (tool input and full output). The main failure mode,
   `order_guessed_without_names`, is only visible when you see that `find_order` returned several
   orders with ids but no product titles; a quote like "526" is useless without that block. Row
   numbers also broke because Langfuse and the export file order the keys differently, so the same
   row number pointed to different cells. All 56 notes saved before this change were upgraded, and
   each quote was checked against its field.

## One limitation that remains

**Decisions save on a single key press, and there is no "pending decisions" view.** In the Labeling
tab, P and A save at once and also write a Langfuse score. During Part E an accidental key press
changed a label and wrote a score; it had to be undone by hand in the label file and in Langfuse.
In the Suggestions tab, one batch 3 card (support-0214) was rejected by mistake and fixed later, and
nothing showed how many cards were still undecided. A pending-decisions counter, an undo for the
last decision, and a confirm step before a Langfuse write would fix this.
