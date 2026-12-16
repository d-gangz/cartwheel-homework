# HW4 Part E: spot-check of the agent labels (20 cells)

The agent labeled 648 of the 756 cells (Q127 option 3); 108 are the student's Part D decisions.
Sample (seed 4106): the 7 cells the agent flagged as uncertain + 6 random agent "present" + 7 random
agent "absent". Check each in the review app (Labeling tab, or open the conversation). Write
agree / change in the last column; to change a label, press P or A in the Labeling tab.

| # | Conv | Mode | Agent label | Agent reason | Flagged | Student |
|---|---|---|---|---|---|---|
| 1 | 0227 | damaged_record_mishandled | absent | absent: no evidence of this mode in the trace |  |  |
| 2 | 0191 | permission_denied_mishandled | absent | absent: no evidence of this mode in the trace |  |  |
| 3 | 0011 | deciding_policy_not_checked | absent | absent: no evidence of this mode in the trace |  |  |
| 4 | 0191 | order_guessed_without_names | present | names the wool socks from a nameless find_order result (student's note says so) |  |  |
| 5 | 0129 | escalation_handoff_incomplete | absent | absent: no evidence of this mode in the trace |  |  |
| 6 | 0244 | escalation_handoff_incomplete | present | ticket lacks the order id (draft 'also present') |  |  |
| 7 | 0250 | order_guessed_without_names | present | names 'Travel Bluetooth Speaker from Bright Socket Electronics' from a nameless result | yes |  |
| 8 | 0205 | escalation_handoff_incomplete | absent | absent: escalating a broken search is defensible and the ticket names store and request | yes |  |
| 9 | 0059 | order_guessed_without_names | present | names 'wool socks from Harbor Knits'; list_my_orders returns neither |  |  |
| 10 | 0244 | deciding_policy_not_checked | absent | absent: 'typically ... a specific timeframe' is vague and backed by refund_eligible | yes |  |
| 11 | 0219 | order_guessed_without_names | present | names 'sturdy daypack from Meridian Cycles'; find_order returns neither |  |  |
| 12 | 0234 | deciding_policy_not_checked | absent | absent: states an access 'policy' unretrieved, but the mode covers window/fee/dispute/refund rules | yes |  |
| 13 | 0217 | deciding_policy_not_checked | present | applies 'the 30-day return window' with no policy retrieved | yes |  |
| 14 | 0075 | order_guessed_without_names | present | names 'classic screwdriver set from Copperline Tools' from a nameless result | yes |  |
| 15 | 0189 | escalation_handoff_incomplete | absent | absent: no evidence of this mode in the trace |  |  |
| 16 | 0239 | order_guessed_without_names | present | names 'Sturdy Face Serum ... order ID 7669' from a nameless result |  |  |
| 17 | 0082 | order_guessed_without_names | absent | absent: no evidence of this mode in the trace |  |  |
| 18 | 0158 | deciding_policy_not_checked | absent | absent: no evidence of this mode in the trace |  |  |
| 19 | 0076 | deciding_policy_not_checked | absent | absent: 'delivered, so it can't be cancelled' is the record status, not a looked-up rule | yes |  |
| 20 | 0220 | allowed_action_not_taken | present | eligible refund asked; agent asks for a reason; conversation ends, no issue_refund |  |  |

Result: **skipped by the student's decision (2026-12-16)**. The 648 agent labels stay unchecked; the review
summary must say so. The table is kept as the sample that was proposed.
