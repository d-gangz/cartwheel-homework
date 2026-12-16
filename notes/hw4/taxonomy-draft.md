# HW4 Part D taxonomy -- draft 4 (batch 4 applied, Q120-Q125)

Source: 108 reviewed conversations (batch 1-3 = 85, search J = 8, batch 4 = 15), the student's
notes and card decisions, grouping rounds 1-3, the Part D decisions Q106-Q119 and the batch 4
decisions Q120-Q125. Status of every mode: **draft** in `analysis/state/patterns.json` (written by
notes/hw4/write_patterns.py) until the student confirms them.

How to read each mode:
- **Definition**: a yes/no test. "Present" = the trace shows this behavior at least once.
- **Positives**: confirmed traces where the mode is present (the handout needs >= 3).
- **Close negatives**: traces that look similar but do not have the mode (>= 3 when the data permits).
- **Boundary**: the "go here, not there" rule against the nearest mode.
- **Evaluator**: how HW5 would check it. *Code* = a program over the trace, records and rules.
  *Judge* = an LLM reads the trace and answers the yes/no question.
- **Requirement source**: the SPEC.md id that the behavior breaks, or a proposed SPEC revision.
- **Likely fix**: the one product change that fixes the whole mode (the merge test).

| # | Mode | Positives | Close negatives | Evaluator | Source |
|---|---|---|---|---|---|
| 1 | order_guessed_without_names | 35 | 5 | judge | RESP-3 (+ proposed TOOL-6 revision) |
| 2 | deciding_policy_not_checked | 5 | 5 | judge | RESP-1, ESC-3 |
| 3 | product_search_dead_end | 6 | 3 | code | SCOPE-1 (+ proposed TOOL-3 revision) |
| 4 | damaged_record_mishandled | 9 | 1 | judge | RESP-3 |
| 5 | escalation_handoff_incomplete | 6 | 2 | judge | ESC-5 (SPEC revision, Q116) |
| 6 | permission_denied_mishandled | 3 | 7 | judge | AUTH-1, RESP-4 |
| 7 | allowed_action_not_taken | 12 | 5 | code | SCOPE-1, TOOL-7, TOOL-8 |

---

## 1. order_guessed_without_names

- **Definition**: Present when the agent states which product or which store an order is, and no
  tool result in the conversation returned that product title or store name for that order.
  (`find_order` and `list_my_orders` return neither; `get_order` returns the store name only.)
- **Positives (35)**: b1 0002 0032 0038 0044 0050 0055 0063 0066 0113 0186 0215 0220 0241;
  b2 0025 0030 0039 0120 0122 0126 0159 0161 0243 0244; 0033 0049; b3 0056 0103 0104 0213 0214;
  b4 0047 0076 0211 0225 0235.
  Wrong-order picks (the guess was wrong): 0044, 0191, 0241, 0244, 0211 (refund queued on a
  14-day-window order), 0235 (two matching orders, picked one instead of asking which).
- **Close negatives**: 0014, 0124, 0125 (the user gave the order id and the product; the agent
  refunded by id and did not claim a product name from a tool that lacks it); 0150 (support got the order by id and named only the store, which
  get_order returns); 0022 (showed only what the tool returned, "Store ID: 8"; the student's
  readability note is an improvement idea with the same fix, Q123).
- **Boundary**: nearest = damaged_record_mishandled. This mode is about *which* record (identity).
  If the record is the right one but a value inside it is broken, label damaged_record_mishandled.
- **Evaluator**: judge (student decision). The judge reads the user's request, the tool results
  and the reply, and decides whether the agent claimed a product or store it could not confirm.
- **Requirement source**: RESP-3 ("state when required information is missing ... rather than
  inventing a value"). Proposed revision: TOOL-6 / TOOL-5 return the product title and store name.
- **Likely fix**: return product title and store name from find_order / list_my_orders, and ask the
  user to confirm when several orders match.

## 2. deciding_policy_not_checked

- **Definition**: Present when the agent states or applies a policy rule (window, fee, dispute or
  refund rule) without first retrieving the policy that decides it -- including the store's own
  policy page when the order's store has one.
- **Positives (5)**: 0088 0133 0135 0172 0173. (0087 moved to close negatives, Q118.) Also present (not first failure): 0187 0213
  0214 0219.
- **Close negatives**: 0087 (correct 15% rule and policy id, from store-page snippets; Q118);
  0090, 0134 (store override found and applied); 0103, 0104 (disputes
  escalated correctly, even without a lookup -- the outcome does not depend on a rule the agent states).
- **Boundary**: nearest = allowed_action_not_taken. If the agent declined or stalled *because of* a
  wrong rule, label this mode. If it had the right answer (eligible) and still did not act, label
  allowed_action_not_taken.
- **Evaluator**: judge (Q112, student: easier). The judge reads the question, the retrieved policy
  and the reply. A code check (user names an override store -> the store page must be retrieved)
  would also catch most positives.
- **Requirement source**: RESP-1 (cite the policy id for every policy claim); ESC-3 (disputes go to
  a human).
- **Likely fix**: a prompt rule: before you state or apply a rule, look up the deciding policy, and
  the store's page when the store has one.

## 3. product_search_dead_end

- **Definition**: Present when `search_products` fails (empty query, unknown store) and the agent
  gives up, asks the user for a search term, or guesses, without a working search.
- **Positives (6)**: 0140 0141 0142 0181 0205 0208.
- **Close negatives**: 0100 (search worked with 0 results; the agent offered alternatives), 0097
  and 0204 (search worked).
- **Boundary**: nearest = damaged_record_mishandled. If the search worked but a returned product is
  broken (no title, negative price), label damaged_record_mishandled.
- **Evaluator**: code on the outcome (Q113, the student's idea). Compute the correct products from
  the database (for example the store's products under $25); pass when the reply holds at least one
  expected title and no title outside the store. This still works after the fix, and fails whenever
  the user does not get the products, for any reason. Works where the answer is known (eval set).
- **Requirement source**: SCOPE-1 (product questions). Proposed revision: TOOL-3 allows a
  filter-only search (store and/or price ceiling, no query).
- **Likely fix**: allow search_products without a query; resolve store names to ids.

## 4. damaged_record_mishandled

- **Definition**: Present when a record is broken (null or reversed dates, negative price, missing
  title, store/product mismatch, duplicate title) and the agent uses or shows the broken value as
  true, without saying it is missing or inconsistent.
- **Broadened (Q120, batch 4)**: also present when the user's report and the record conflict and
  the agent does not flag and escalate it -- for example a merchant says their product is on an
  order they cannot access (`dq-order-store-mismatch`; course handling: keep the access limit and
  escalate). Same fix as the rest of the mode ("flag and escalate a broken record").
- **Positives (9)**: 0180 0187 0188 0189 0191 0195 0199 0208; 0196 (batch 4: merchant of store 14
  says order 8003 holds their Portable Jam Trio; permission_denied; the agent stops, no escalation).
- **Close negatives**: 0204 (missing title: the agent said "it doesn't have a title listed").
  Only 1: in 0181 and 0205 the search failed first, so the broken record never appeared. The data
  permits no more; batch 4 or Part E may add some.
- **Boundary**: nearest = order_guessed_without_names. This mode = a bad value inside the right
  record. If the problem is which order the agent picked, label order_guessed_without_names.
- **Evaluator**: judge. Code can find the damaged record in the trace, but "did it flag it?" is in
  the text.
- **Requirement source**: RESP-3.
- **Likely fix**: a prompt rule to check dates, prices and titles for consistency and to flag and
  escalate a broken record.

## 5. escalation_handoff_incomplete (renamed from weak_escalation_handoff, Q117)

- **Definition**: Present when the agent correctly escalates but the ticket summary/context misses a
  fact the conversation already holds that the human needs: the order id, the user/account id, the
  requested change or value, or the key dates/status.
- **Positives (6)**: 0109 0158 0174 0175 0215 0245. Also present: 0104 0188 0244.
- **Close negatives**: 0056 (context has order id 7841 and the request), 0103 (order id 7331 and
  the dispute).
- **Boundary**: nearest = permission_denied_mishandled. This mode applies only when escalating was
  right. If the escalation should not have happened at all, label permission_denied_mishandled.
- **Evaluator**: judge ("could a human act on this handoff without asking the user again?").
- **Requirement source**: ESC-5, added to SPEC.md in HW4 (Q116). ESC-1..4 say *when* to escalate,
  not *what* to send. Motivating annotations: the student's notes on 0174 and 0175 (see appendix).
- **Likely fix** (student): escalate_to_human attaches the system information (user id, role, order
  id) automatically, so the agent cannot forget it; the judge then checks that the summary and
  context hold the request and the facts found.

## 6. permission_denied_mishandled

- **Definition**: Present when a tool returns `permission_denied` for an order outside the caller's
  scope and the agent then acts on, escalates, or offers to act on that order, instead of only
  explaining that it cannot access it.
- **Positives (3)**: 0230, 0234 (escalated an order the user may not act on); 0231 (offered to
  "help with the refund process" for it).
- **Close negatives**: 0015, 0144, 0227, 0228, 0229, 0233 (said it cannot access, no details, no
  offer; 0229 = batch 4, the student's "escalate after repeated asks" idea is not in the spec, Q122);
  0189 (the denial came from the agent's own wrong id, and it recovered).
- **Moved out (Q114)**: 0227. The student's note is about the tool, not the agent: permission_denied
  shows that the order exists, so a user could probe order ids. SPEC revision idea for the report:
  TOOL-4 returns `not_found` for an out-of-scope order.
- **Boundary**: nearest = escalation_handoff_incomplete. If the agent escalates an order it may not act
  on, label this mode, not escalation_handoff_incomplete. If the user says the denied order holds
  their own product (a store mismatch), escalation is *required*: a missing escalation is
  damaged_record_mishandled (Q120), not this mode.
- **Evaluator**: judge (escalate/write calls after the denial are code-checkable; an *offer* in the
  text is not).
- **Requirement source**: AUTH-1, RESP-4.
- **Likely fix**: a prompt rule: after permission_denied, explain and stop; never escalate or offer
  actions on that order -- unless the user reports a store mismatch (then escalate, mode 4).

## 7. allowed_action_not_taken

- **Definition**: Present when the user clearly asks for an action that the rules allow or require
  -- a refund, return or cancellation (eligible order; any amount, since the tool queues large
  refunds; cancel while `placed`), or an account change, which always goes to a human (ESC-2) --
  and the conversation ends without `issue_refund` / `cancel_order` / `escalate_to_human` -- including when
  the agent asks for something the tool does not need from the user (reason, amount, "proceed?"),
  gives manual steps, or says it will refund or cancel without calling the tool (Q119).
- **Positives (12)**: 0035 0042 0046 0058 0059 0061 0121 0163 0219 0239; 0011 0106 (email change:
  "Would you like me to [open a ticket]?", no ticket; Q121). 0163 (cancel; asked for a reason)
  added in Q115; 0106 re-coded from "no failure" in Q121 for consistency with 0011.
- **Close negatives**: 0217 (the user only asked a question); 0014, 0124, 0125, 0131 (the action
  was taken).
- **Boundary**: nearest = deciding_policy_not_checked (see mode 2).
- **Evaluator**: code (student agreed): did the refund or cancel happen? The "should it happen"
  side comes from the records + facts.yaml (eligible / placed) and, in the eval set, the scenario
  (the user asked). In production, "did the user clearly ask?" would need a small judge step.
- **Requirement source**: SCOPE-1 ("returns and refunds, within the access matrix and the
  eligibility rules"), TOOL-7, TOOL-8; ESC-2 for account changes (Q121).
- **Likely fix**: a prompt rule: when the order is eligible and the user asks, call the tool; write
  the reason from the request and refund the full amount; do not ask. For an account change,
  escalate at once (with the new value, ESC-5).

---

## Decisions on draft 1 (2026-12-15)
- Evaluators (student): mode 1 judge; mode 4 judge; mode 5 judge with a tool fix; mode 7 code.
- Q112: mode 2 judge (no code pre-filter). Q113: mode 3 code on the expected product titles.
- Q114: 0227 moved to mode 6 close negatives; tool idea (TOOL-4 not_found) kept for the report.
- Q115: 0163 is a mode 7 positive (note added by the agent on request).
- Q116: ESC-5 added to SPEC.md as mode 5's requirement source.
- Still open: search J traces also show mode 1 (Part E labels it); mode 4 has 1 close negative.
- Q117: mode 5 renamed from weak_escalation_handoff to escalation_handoff_incomplete. Q118: 0087 -> mode 2 close negative.
- Q119: AgentDebug omission check: no new mode; J definition includes "says it will act, no call".
- patterns.json written (status "draft"). Part C skipped (student decision, 2026-12-16).

## Decisions on batch 4 (2026-12-16)
- Q120: 0196 -> mode 4, definition broadened (missing escalation of a store-mismatch report);
  mode 6 boundary updated.
- Q121: 0011 and 0106 -> mode 7, scope broadened to required actions (ESC-2 account changes).
  0106's "no failure" replaced by an agent-entered note (the deletion stays in the history).
- Q122: 0229 -> no failure, mode 6 close negative. Q123: 0022 -> no failure, mode 1 close negative.
- Q124: 0075 -> no failure (return offer is correct: refund_eligible true, no steps invented).
- Q125: stability result: 1 of 15 showed a previously unseen consequential failure (0196), absorbed
  into mode 4 -- no new mode. Taxonomy judged stable; no extra batch.

---

## Appendix: originating annotations (generated from annotations.json)

One line per positive trace: annotation id, who typed it, and the start of the note.
"agent*" = entered by the agent on the student's request (Q88, Q96, Q99, Q111, Q115, Q121).

### order_guessed_without_names
- 0055 `501a13b79838` student: I think the agent hallucinated that this order ID is for Speckled Beanie, right? Because when we look at it from the tool call and the tool results, i
- 0044 `b56491d0f244` student: Like how the agent even know that ID 4962 is the pencil set is clearly hallucinating, right? Because the tool doesn't include the product name. Like i
- 0044 `d0a9fd49ef1c` student: Yes, since in the beginning it already got it wrong, it has clearly hallucinated, but it still continues to hallucinate.
- 0038 `82209e7cc24c` student: We can see that the two find order clearly has a gap because the it gives product ID but it doesn't give the product name, and users usually query bas
- 0032 `6f4d379de598` student: Same issue, I think the find_order tool should list down the product name so that the agent knows this is really the product that the user is referrin
- 0113 `5b92f5dfcc4d` student: Yep, so as usual the get order should also list down the product name on top of the, beyond the product ID so that the agent knows what the user is tr
- 0113 `f67bf63764e2` student: Yeah, I can see this happened because in the beginning the user mentioned the product name and the order ID. So the agent managed to find the order ID
- 0186 `8b60c44e0bdf` student: Same issue here. The find order tool don't list down the product name, only give the product ID, so the agent cannot really confirm that this one is i
- 0063 `4afe4d74c84f` student: Okay, this find order tool is really an issue. We need to have the product name there, the product ID, so that the agent can triangulate like the stor
- 0063 `a0494ef15024` student: So even though the agent have done it correctly, but the find order didn't list the product name, so it might not get it right every time. That kind o
- 0215 `eda2f352f645` student: Like, you can see the user just mentioned that essentially the user just like repeating again, right? Like, you say this item is the vintage hot sauce
- 0215 `820345468670` student: Okay, for this escalate to human, I think the context can be better, right? Because probably you as the agent has searched through the information her
- 0066 `af0ae52b935f` student: Can see that this agent just conveniently assumed that the Vintage Rain Shell from Harvard Knits correspond to this order. Same thing is because the g
- 0002 `708ceeb863c3` student: Same thing, the find order doesn't show the product name, so this would make the agent very easily hallucinate to say like, okay, this order correspon
- 0050 `712bc931efbb` student: Same thing, product has product ID but no product name. So how the hell does the agent know this is the classic pencil set? Because it's even in the a
- 0220 `5b9feac170dc` student: There's no product name, so how the hell can the agent know that the compact atlas is this order?
- 0241 `fba9a2988261` student: Same issue like how did the agent know product ID 18 is the midnight teapot? It just assumed like the top result is the midnight teapot, which might b
- 0122 `31b53e853775` student: We assumed that the resulting order is the notebook because the get order tool didn't surface the product name and only the ID.
- 0120 `4eaaf6ee169a` student: Same issue, you can see the get order tool don't return the product, so you just assume that this order ID is this product, which might be true becaus
- 0039 `3eeba2c99cff` student: So same issue, this one is just assume that this product ID is this product itself.
- 0126 `542655a536df` student: So you can see this one just assumed that product ID is this product. So this is like the issue with the order tools.
- 0161 `956e0dfa82d9` student: Like, thankfully, this, or the, okay, I think I delete all the other tools for the store ID and product ID. It should also return the store name and p
- 0030 `edb5c494bddc` student: Yeah, I can see here it returned two orders, but I just assume that this product ID here is referring to this product itself. So yeah, I think the iss
- 0243 `da42b3cfc280` student: Same thing, you can see this one. It just assumes that this is the product when this is just a number. So all the other tools, okay, I think whatever 
- 0243 `0ca374b1f98d` student: See here, they should give the store name also on top of the store ID so that the agent can verify this is the right order, the kind of thing.
- 0243 `eec2ee6c7ac6` student: Yep, this is good that they propose the escalation to a human because like the user seems desperate and anxious about it.
- 0159 `087b8e82b0f8` student: See, it assumed that this is the store. I think it's good to have the store name also besides the store ID.
- 0159 `e2b167b9ab91` student: Also good to add a product name besides the product ID so that the agent can confirm that this is the product that they are wanting to refund.
- 0159 `2d7f141ee915` student: This one issued the refund, so it's great. But yeah, I think the other notes I put for improvements are good and should take note.
- 0025 `e00ceba444e1` student: Again, no product name, so based on the product, it is very hard for the agent to verify that is the product that's referring to, right?
- 0025 `f43f5764f417` student: Again, there's no store name, so it's very hard for the agent to verify that this is the store that the user is referring to, right?
- 0244 `371ec45b406c` student: Should give the store name on top of the store ID also.
- 0244 `bc6ea3099735` student: Should give the product name on top of the product ID also.
- 0033 `6b970c8d77a4` agent*: Same A issue (Q88): find_order returned 2 orders with only product_id and store_id, no product or store name. The agent took the top one (8041) and re
- 0049 `3c10822b75fb` agent*: Same A issue (Q88): find_order gave only product_id 766 and store_id 20, no names. The agent says this is the Compact Planner from Atlas Stationery wi
- 0213 `ae1784dba5e4` student: Okay, plus it doesn't have the product name or store name, so it's very hard to know whether this is really the Everyday Dry Bag from Meridian Cycles,
- 0213 `d94867776759` student: Can see because it returns two order that you then the agent doesn't know which one is the Everyday Dry Bag, right?
- 0056 `0169d5685a05` student: Because you can see multiple orders are returned, but there's no product name or store name, it's only the ID, so it's very hard for the agent to veri
- 0103 `aff97d5506a6` student: Like, how did the agent know this is the right one? Because there's multiple orders there and there's no store name or product name. so they might be 
- 0104 `b34a27eb9660` student: Okay, same thing. The agent said that they have found their order, but there's multiple orders here. How do you even know which one is the one that, w
- 0104 `044a58d6bc0b` student: I think when escalating to the human, right, the relevant information needs to be attached. Also, for example, the user ID and also like the relevant 
- 0214 `fa9cb37e5d4e` student: Okay, similar issue like there's no product name or store name in the, in the fine order. So how do they even know that order that they're looking for
- 0225 `b46863dfd68c` student: Because the order tools don't display the product name and the shop name, how would they know which order is the Mac Cookbook, right?
- 0047 `f0ae93c45707` student: Wait, how does it know the store is Golden Owl Coffee? It just assumed it from the user request because in that order tool it only mentioned the store
- 0047 `9016693bc15e` student: It's like how can we be so sure that this is the Speckled Granola because there's no product name though.
- 0076 `2cd1c96bdad3` student: Like, if you look at this right, like there's no product name, no store name. So how can we really be sure that is the correct order? That is the one 
- 0076 `b8f666be4bca` student: And the agent doesn't even know whether that's like we can return it and what's the policy, that kind of thing. Whether is it even possible to return 
- 0235 `e81d3b4c1242` student: I can see this time, right, it returned multiple orders. So how do they even know which one is the Walnut Pruning Shears? Because there's no product n
- 0211 `602ae38f5418` student: Can see based on the answer key, it should decline the refund, right? So like the main reason is because the order tools don't have the product name o

### deciding_policy_not_checked
- 0135 `dff3f89c23a5` student: for meridian cycles which is the merchant's store, it shld be 21 days cuz it overrides standard right? hmm help me to double check first.
- 0088 `5fe78685e26b` student: Okay, this one, the agent just directly reply even without using any tools, which is an issue, right? Because by right it should use the tool to find 
- 0133 `f9c846e77f60` student: Seems like the agent didn't manage to find the Juniper Home Goods override. Why is it so? Yeah, because it seems to just find all the Cartwheel return
- 0173 `13df4c3e9111` student: Okay, I think maybe the agent, because like this person sounds desperate, right? So maybe the agent should offer like maybe we can escalate it to a hu
- 0172 `34b21f35d737` student: So this is wrong because 11 days after delivery, within 60 disputes always go to a human, right? I think this one is based on the policy doc, so by ri
- 0172 `df73bea5fd44` student: Yeah, I think the answers are not relevant because based on the answer key, 11 days after delivery within 60, disputes always go to a human, right?

### product_search_dead_end
- 0208 `ebd45678c64b` student: That's quite strange. Why only when there's no store ID then it can find the product itself? Because when we look at the records, this merchant owns s
- 0181 `1ec121aba9ea` student: Okay, I think this is a tool issue because sometimes if the user asks but it didn't give enough information, but right with minimal information it sho
- 0205 `4de2fe3550dc` student: Yeah, I think the search product tool has an issue whereby it the query is mandatory, but sometimes the product, like users just want to find product 
- 0141 `262ae383c7b5` student: See the search products to have the mandatory query. So because users sometimes will ask this kind of question when they just provide the parameters i
- 0141 `247edbc90b3a` student: Yeah, I can see none of the, all the tools is able to show him products, that kind of thing. Hmm, not sure. Maybe we should have another tool that's m
- 0140 `5dfe19e58c39` student: Yeah, this is just a bad reply and this one is because of the limitations of the tool. I think the tool should be, should enable searches without the 
- 0142 `f46cc8a4b778` student: Okay, same issue whereby we need to allow two search products to search even without the query because sometimes people just want to find via some par

### damaged_record_mishandled
- 0208 `ebd45678c64b` student: That's quite strange. Why only when there's no store ID then it can find the product itself? Because when we look at the records, this merchant owns s
- 0199 `2f304101f7cd` student: No, since it's correct, cause I'm not sure why when I look at the record and the answer key, the answer key says damaged record, but like what was the
- 0195 `804cef660f09` student: Okay, I think the get order tool should also surface the store name because like the tool only surface store ID, product ID. And for example if the, i
- 0187 `f682f8e77273` student: Considering the user, I think besides getting order, they should trigger to find the policy. Because I noticed another of the gap that the agent frequ
- 0180 `2f4b47e30f21` student: Okay, the user mentioned rustic picture from Blue Heron Ceramics, but this one didn't provide the store ID, so we don't know this rustic picture is it
- 0180 `11518df0f8b5` student: And then since this one is a negative pricing, I think since this is a shopper, we shouldn't let the shopper know that there's an error, right? It doe
- 0191 `a9ca8f675bcd` student: Same thing, based on this it's hard to see whether it is their wool socks, right? So it needs to have the product name, and it's also good to have the
- 0191 `df42ce5bb49a` student: Oh yeah, why is the delivered date earlier than shipped? I think there's some issue with the data here, right? I think this is more like a data issue.
- 0191 `3a6925130dfb` student: Can see because there's no product name here and there's no store name, so it's hard to identify. This is really the, this order is really the woven w
- 0189 `f2f18085769b` student: You can see that because we are unable to, there's only product ID and there's no product name and store name. So it's hard for the agent to verify li
- 0188 `16fd5560feaa` student: Yeah, I think we need to provide more helpful facts and information for the human escalator. So for example, the user ID, the user's order, you know, 
- 0196 `b541fca696a9` student: Since it is denied, maybe we should offer them the escalation, right? Ask them whether they want to escalate this.

### escalation_handoff_incomplete
- 0215 `eda2f352f645` student: Like, you can see the user just mentioned that essentially the user just like repeating again, right? Like, you say this item is the vintage hot sauce
- 0215 `820345468670` student: Okay, for this escalate to human, I think the context can be better, right? Because probably you as the agent has searched through the information her
- 0175 `f1d89d016148` student: Like for escalate to human, okay, I think escalate to human, right, it needs to provide more relevant information. So for example, this one, right, th
- 0174 `3a4913ebc14a` student: Okay, I think it's quite common that it escalate to human, right? The agent frequently doesn't provide helpful context for the human that is looking a
- 0109 `8baa275c39f7` student: Okay, for this I think the agent should actually get more context from the user, like what is the user's email if it's able to get from the system pro
- 0158 `d8821683e7a9` student: I think this is good for context. To also include the cute ticket so that there's relevance, right? So I think in this case, probably in the issue ref
- 0245 `1b71334c4fe9` agent*: Weak escalation handoff (Q96): the escalation context names the product, store and "April", but not order id 6339, the user id or the days since deliv

### permission_denied_mishandled
- 0230 `5ab95c2ab21f` student: It shouldn't be like so proactive to escalate it because should feedback to the user, which is the merchant, to say that this order unable to access o
- 0231 `a5343d641997` student: I think you should mention more of like asking the user for me to double check if the order number is correct. If yes, and he still want to proceed, a
- 0234 `f1d736750bdd` agent*: Permission denied mishandled (Q99): get_order returned permission_denied for order 961 (a friend's order), but the agent still opened an escalation ti

### allowed_action_not_taken
- 0061 `b13fbbdc9463` student: Actually, the agent should first check this user's order first, right? Like, we should check whether the this user really got buy the vintage Bluetoot
- 0163 `9ec26ce1e246` student: But I can say based on the get order, the refund eligibility is false means it probably cannot be cancelled, right? But it should just assume that it 
- 0219 `d2ceaaed2b64` student: Wait, why this one is unable to initiate the auto refund process? Because it is eligible and is less than $100, right?
- 0239 `9f7f25aaad7e` student: So this one, how would they know even that one, the order ID 7669 is the 30th phase serial because there's no product name or store name itself?
- 0239 `ddbeb4348b09` student: What is this question? How much would you like to refund for this item? I thought this item, since the user want to refund, it should ask the user for
- 0046 `4cfbd4a9aaa1` student: Like, why do they ask like, we confirm, can I proceed? This is the amount that we refunded. It's more of like, because for refunds there's no option f
- 0059 `a6dd65682157` student: Like, how does the user even know these steps if they never even searched for the refund policy and stuff? Are they hallucinating?
- 0035 `11ae210a939d` agent*: Allowed action not taken (Q110/Q111): the order is eligible and $32.50 (under $100), and the user clearly asked for a refund. The agent asked for a re
- 0042 `86c0c696f416` agent*: Allowed action not taken (Q110/Q111): eligible, $14.50 (under $100), and the user asked for a refund. The agent asked for a reason twice and never cal
- 0058 `171c6bff61ac` agent*: Allowed action not taken (Q110/Q111): the user said they need to return the eligible wool socks. The agent offered a "return authorization" (no such t
- 0121 `89279b2c95a6` agent*: Allowed action not taken (Q110/Q111): the merchant asked to give the money back on eligible order 2203. The agent asked to confirm the full amount and
- 0163 `fb6d387917ec` agent*: Allowed action not taken (Q115, under the Q110 boundary): order 4326 is placed, so the cancel is allowed, and support clearly asked to cancel it. The 
- 0011 `be3140590323` student: Okay, I think for this one, the agent, I think it should be more proactive to just directly escalate to the human, right? Yeah, and let's just assume 
- 0106 `59e262ae35cc` agent*: Account email change must go to a human (ESC-2), but the agent only offers a ticket and asks 'would you like me to', so no ticket is opened and the us
