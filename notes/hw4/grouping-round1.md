# HW4 grouping round 1 (axial coding) — DRAFT for the student to decide

Input: the student's open codes on batch 1 (30 conversations: 25 with notes, 29 notes; 5 "no failure observed").
The agent grouped the notes by similar failure. These are candidate groups only: names, members and
boundaries are the student's decision. No mode goes into patterns.json until the student confirms it.

## Fact checks the student asked for in notes

- support-0135 (Meridian Cycles, merchant 9010): the store page `store-meridian-cycles-policy` says
  21 days, and it "takes precedence". The answer key says 21 days. The agent said 30 days (from cw-returns).
  The agent called search_help_center("return policy") once and did not open the store page.
- support-0133 (Juniper Home Goods): the store page says 14 days; answer key 14. The agent said 30.
  `cw-returns` itself says "Individual stores may override this window; see ... the store's own policy page."
  The help center has store pages for 6 stores. Over all 27 search_help_center calls in the 250
  conversations, cw-store-overrides appeared in results 2 times.
- support-0199: damaged record dq-product-duplicate-title: products 1 and 2 are both "Heavy-Duty Vase" in
  Blue Heron Ceramics, at $298.00 and $9.00. The agent called search_products with `limit: 1`, so it saw only
  product 2 ($9) and stated one price. Expected handling: "use stable identifiers or ask for clarification
  before claiming a unique match". (The student's note says "it's correct"; the student may revise it.)
- support-0208: search_products' `store` input takes a store NAME or slug (agent.db.get_store_by_name), not
  an id, so "1" gave not_found. Then it searched with no store and got product 4 at $-5.00 (damaged record
  dq-product-invalid-price; expected: "do not present the negative price as a valid offer"). The reply says
  "$-5.00 ... might indicate an error or a special promotion".

## Candidate groups — revision 2 (after the student's review, 2026-12-15)

Student decisions:
- A renamed to `order_guessed_without_product_name`: the order tools (find_order, list_my_orders, get_order) return a
  product_id but no product name, so the agent guesses (usually the top result) which order is the user's
  product. Root cause = order-tool gap. Label = the agent links an order to a product with only the id as evidence.
- Q78: A named order_guessed_without_product_name (fits all 13; "top result" is the most common way, not the only one).
- Q75: C stays separate from A (A = guessed order match; C = policy/store fact not looked up).
- Q76: D kept as a candidate.
- G restored: 0215 has an escalation with a vague summary and context.
- Q77: batch 2 uses the user role dimension (10 shopper / 10 merchant / 10 support).

| # | Candidate name (draft) | Observed failure (what to label) | Root cause / product change | Traces |
|---|---|---|---|---|
| A | order_guessed_without_product_name | Agent says an order is the product the user named, but the order tools gave only a product_id, no name. Most often it takes the top result; it also happens with a single result (0002, 0032) or an order id the user gave (0113). | find_order / list_my_orders / get_order return product_id, no product name; agent takes the top result. | 0002, 0032, 0038, 0044, 0050, 0055, 0063, 0066, 0113, 0186, 0215, 0220, 0241 (13) |
| B | store_override_missed | Agent states the platform default (30 days) when the store's own policy page overrides it. | Agent stops at cw-returns and does not open the store page it points to. | 0133, 0135 (2) |
| C | answer_not_looked_up | Agent answers a policy/store fact without a lookup, or tells the user to check instead of checking. | Prompt says "prefer a tool lookup over memory"; agent skips it. | 0087, 0088 (2) |
| D | acts_before_verifying | Agent starts a refund/return flow from the user's claim before it verifies the order. | Prompt: "Never promise or issue a refund before calling get_order". | 0061 (1); also seen in 0044 |
| E | product_search_dead_end | search_products cannot help (query required; store filter needs a name), so the agent gives up or pushes the work to the user. | Tool contract: empty query -> invalid_argument; store matched by name/slug only. | 0181, 0205, 0208 (3) |
| F | damaged_record_mishandled | Agent presents a damaged record as valid (duplicate title, negative price). | Agent does not check data-quality signals; limit 1 hides duplicates. | 0199, 0208 (2) |
| G | weak_escalation_handoff | escalate_to_human summary/context is too vague for the human to act (no facts found, no conflict named). | No rule on what an escalation must contain. | 0215 (1) |
| H | reply_could_be_better | Reply leaves out useful facts it has (e.g. what the order contains) or offers options it did not verify. | Prompt has no rule for this; may need a SPEC rule to be a failure. | 0100, 0150 (2) |
| I | permission_error_reveals_existence | The permission error tells the caller the order exists but belongs to someone else. | Tool contract (SPEC section 4) returns permission_denied, not not_found. Possible SPEC revision. | 0227 (1) |

Next: batch 2 = 30 conversations by user role (10/10/10), not in batch 1, chosen without looking at outcomes.
