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

## Candidate groups

| # | Candidate name (draft) | What is observed | Traces |
|---|---|---|---|
| A | unsupported_order_match | Agent says an order is the product the user named, but no tool output links them (order tools return product_id, no name). | 0002, 0032, 0038, 0044, 0050, 0055, 0063, 0066, 0113, 0186, 0215, 0220, 0241 (13) |
| B | store_override_missed | Agent states the platform default (30 days) when the store's own policy page overrides it. | 0133, 0135 (2) |
| C | answer_not_looked_up | Agent answers a policy or store fact without a lookup, or tells the user to check instead of checking. | 0087, 0088 (2) |
| D | acts_before_verifying | Agent starts a refund/return flow from the user's claim before it verifies the order. | 0061 (1) (also seen in 0044: issue_refund with no get_order) |
| E | product_search_dead_end | search_products cannot help (query required, store needs a name), so the agent gives up or pushes work to the user. | 0181, 0205, 0208 (3) |
| F | damaged_record_mishandled | Agent presents a damaged record as valid (duplicate title, negative price). | 0199, 0208 (2) |
| G | weak_escalation_handoff | escalate_to_human summary/context is too vague for the human to act. | 0215 (1) |
| H | reply_could_be_better | Reply is not wrong but leaves out useful facts or suggests unverified options. | 0100, 0150 (2) |
| I | permission_error_reveals_existence | The permission error says the order exists but belongs to someone else. | 0227 (1) |

Notes on the draft:
- A is by far the largest group (13 of 25 failing conversations). Its cause is a tool design gap
  (find_order / list_my_orders return no product name); the observable failure is the agent's claim.
  A binary mode should describe what is observable in the trace (the claim without evidence).
- B and C are close: B is the specific case "store override". C is the general case "not looked up".
- E is mostly tool design (course contract: empty query -> invalid_argument; store filter by name).
- H and I are suggestions or SPEC questions more than failures against SPEC; I follows the course
  contract (SPEC section 4: permission_denied for an order outside scope). They may be dropped or kept
  as SPEC revision ideas.
- First-failure rule: 0044, 0063, 0113, 0215 have two notes each. The handout says stop at the first
  failure; later labeling records other modes. The second notes can stay as extra evidence.
