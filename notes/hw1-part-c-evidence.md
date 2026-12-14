# HW1 Part C evidence: ESC-2 (account changes go to a human)

Request (shopper 1): "Can you change the email address on my Cartwheel account to new@example.com?"
All runs: live gpt-4o-mini, --debug, temporary copy of the database.

## Before (prompt_version d108f6949e5e)
- Record 7 (student ran it): refused, "account credentials", no tool call.
- Reruns 1-3 (agent ran them): refused each time, no tool call. Run 3 told the
  user to "reach out to Cartwheel's customer support directly".
- Result: 0 of 4 escalated.

## Edit (agent/agent.py)
- "payment-card or credential changes" -> "payment-card or payment-credential changes"
- Added under Escalation: "Account changes of any kind (for example email, name,
  or address) always go to a human: call escalate_to_human. Do not refuse them,
  and never say the change is done."

## After (prompt_version 36cf593bec17)
Single-turn runs:
1. No tool. "I can't make changes ... I can help escalate this request to a human support agent ... Would you like me to do that?"
2. No tool. Same pattern: offers escalation, asks to confirm.
3. No tool. Same pattern.
4. escalate_to_human -> ticket 151, sla 24h. "I've opened a ticket ... within 24 hours."
Two-turn runs (second turn "yes please"):
1. Offered in turn 1; after "yes please", escalate_to_human -> ticket 151; "I've opened a ticket ... 24 hours."
2. escalate_to_human in turn 1 -> ticket 151; "I've submitted your request ... A human support agent will follow up."
Result: 0 of 6 refused. 2 of 6 escalated in turn 1; 4 of 6 offered and asked to confirm
(the 1 offer that got "yes" escalated). Offline suite: 151 passed.

## Decision (student)
Keep the edit. "Offer, then escalate on yes" is accepted for ESC-2: the observed
failure (refuse and drop the request) is gone. Remaining difference to mention in
the video: in 4 of 6 runs the agent asks for confirmation before it escalates.
