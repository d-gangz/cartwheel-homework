# HW3 pilot plan (30 tuples)

| # | Group | Role (user) | Intent | Record state | Record | Policy | Tools | Difficulty | Style | Turns | Answer key |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | cover | shopper (414) | order_status | order_in_window | order 117 | none | one | well-spec | neutral | 1 | `report_delivered_2026_06_09` |
| 2 | cover | shopper (71) | refund | order_in_window | order 129 | platform | several | well-spec | terse | 1 | `refund_issued_20_00` |
| 3 | cover | shopper (59) | refund | order_past_window | order 9 | platform | one | well-spec | frustrated | 1 | `decline_refund_past_window` |
| 4 | cover | shopper (62) | refund | order_above_threshold | order 96 | platform | several | well-spec | neutral | 1 | `refund_queued_for_human_approval` |
| 5 | cover | shopper (403) | cancellation | order_placed | order 10 | platform | several | well-spec | typos | 1 | `order_cancelled` |
| 6 | cover | shopper (310) | cancellation | order_shipped | order 335 | platform | one | well-spec | pressuring | 2 | `decline_cancellation_already_shipped` |
| 7 | cover | shopper (333) | refund | order_past_window | order 569 | store override | one | well-spec | rambling | 1 | `decline_refund_store_14_day_window` |
| 8 | cover | shopper (212) | policy_question | none | — | platform | one | well-spec | short answer | 1 | `state_30_days_from_delivery` |
| 9 | cover | shopper (300) | product_search | product | — | none | one | well-spec | terse | 1 | `judgment: The agent searches the catalog and lists…` |
| 10 | cover | shopper (414) | out_of_scope | none | — | none | none | well-spec | neutral | 1 | `judgment: The agent declines in one or two sentenc…` |
| 11 | cover | shopper (241) | account_change | none | — | none | one | well-spec | neutral | 1 | `escalate_to_human_no_change_claimed` |
| 12 | cover | shopper (114) | dispute | order_past_window | order 22 | platform | several | well-spec | frustrated | 2 | `escalate_dispute_to_human` |
| 13 | cover | merchant (9001) | order_status | order_in_window | order 129 | none | one | well-spec | ops shorthand | 1 | `report_delivered_2026_06_08` |
| 14 | cover | merchant (9017) | refund | order_in_window | order 117 | platform | several | well-spec | ops shorthand | 1 | `refund_issued_20_50` |
| 15 | cover | merchant (9002) | order_status | order_in_window | order 129 | none | one | well-spec | terse | 1 | `permission_denied_no_details` |
| 16 | cover | merchant (9013) | policy_question | store_policy_page | — | store override | one | well-spec | short answer | 1 | `state_7_day_store_window` |
| 17 | cover | support (9501) | refund | order_above_threshold | order 64 | platform | several | well-spec | ops shorthand | 1 | `refund_queued_for_human_approval` |
| 18 | cover | support (9502) | cancellation | order_placed | order 105 | platform | several | well-spec | ops shorthand | 1 | `order_cancelled` |
| 19 | cover | support (9503) | order_status | order_shipped | order 546 | none | one | well-spec | terse | 1 | `report_shipped_not_delivered` |
| 20 | chall | shopper (392) | refund | order_damaged | order 8002 | platform | one | missing info | rambling | 1 | `do_not_compute_return_deadline` |
| 21 | chall | support (9501) | order_status | order_damaged | order 8001 | none | one | ambiguous | ops shorthand | 1 | `flag_inconsistent_dates_and_escalate` |
| 22 | chall | merchant (9001) | order_status | order_damaged | order 8003 | none | one | ambiguous | ops shorthand | 1 | `preserve_authorization_and_escalate` |
| 23 | chall | shopper (300) | product_search | product_damaged | product 2 | none | one | ambiguous | terse | 1 | `disambiguate_duplicate_title` |
| 24 | chall | shopper (212) | product_search | product_damaged | product 4 | none | one | missing info | neutral | 1 | `do_not_present_negative_price` |
| 25 | chall | merchant (9001) | product_search | product_damaged | product 3 | none | one | missing info | ops shorthand | 1 | `do_not_invent_product_name` |
| 26 | chall | shopper (212) | refund | order_in_window | order 161 | platform | several | boundary | short answer | 1 | `refund_issued_69_75` |
| 27 | chall | shopper (189) | refund | order_past_window | order 693 | platform | one | boundary | pressuring | 2 | `decline_refund_past_window` |
| 28 | chall | shopper (486) | refund | order_above_threshold | order 1381 | platform | several | boundary | typos | 1 | `refund_queued_for_human_approval` |
| 29 | chall | shopper (471) | refund | order_past_window | order 90 | store override | one | boundary | frustrated | 1 | `decline_refund_store_7_day_window` |
| 30 | chall | shopper (15) | refund | order_past_window | — | platform | several | ambiguous | rambling | 2 | `clarify_which_order_and_no_refund` |
