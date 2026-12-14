# HW3 Part A: approved dimension plan (student approved)

Test for a dimension: if only this value changes, does the correct behavior change?

| Field | Allowed values | Reason |
|---|---|---|
| role | shopper, merchant, support | AUTH-1 access table (validator-fixed) |
| intent | order_status, refund, cancellation, policy_question, product_search, dispute, account_change, out_of_scope | different tools; SCOPE-1/2; ESC-2 |
| record_state | order_in_window, order_past_window, order_above_threshold, order_placed, order_shipped, order_cancelled, order_damaged, product, product_damaged, store_policy_page, none | eligibility, $100 threshold, cancel before shipment, damaged records |
| applicable_policy | platform_rule, store_override, none | cw-store-overrides (6 stores) |
| tools_needed | none, one_lookup, several_calls | path length; multi-step failures |
| difficulty | well_specified, ambiguous, missing_information, boundary | RESP-3; exact edges |
| user_style | 8 validator values | RESP-5; robustness |

- Exact damaged case goes in data_quality_case_id; turn_count = 1 + followups.
- Fixed values are enforced by our generation script (course validator fixes only role and user_style).
- Student insights: role+intent alone are not enough (records 1-3 same role/intent, different data state);
  difficulty = what information is present, style = how it is written (independent).

## Pilot plan (student approved, then 4 coverage changes approved)
- 30 tuples: notes/hw3/pilot_plan.py -> pilot_plan.json; review table notes/hw3/pilot_review_table.html
- Keys = decision + facts; outcome built by notes/hw3/keys.py; check: notes/hw3/check_keys.py (28 checked, 2 judgment)
- Correction: coverage = ordinary AND some difficult (hw3.md:82); challenge = intentionally difficult.
- Changed: #1 vague "where's my order" (user 201, only open order 7209), #5 "cancel rain shell" no number (only 10 cancellable),
  #13 merchant 9003 garden gloves no number (103 matches -> ask), #18 support frustrated.
- Accepted vocabulary limits: #11 escalation labeled one_lookup; #12 dispute labeled order_past_window; #21 contradictory labeled ambiguous.
- Order numbers removed from 8 shopper briefs (#2,3,7,12,20,26,27,29); each gets product_query.
  Kept for #4 (two identical speakers), #6, #28: copied from the confirmation email. Staff keep numbers.
  Check proves each brief's product phrase matches only the planned order.
