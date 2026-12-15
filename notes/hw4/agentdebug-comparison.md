# HW4 Part D: comparison with the AgentDebug taxonomy (decided: Q117-Q119 as recommended)

Source: Zhu et al. 2025, "Where LLM Agents Fail and How They can Learn From Failures"
(arXiv 2509.25370), Table 2 "AgentErrorTaxonomy": 5 modules, 17 error types. Read on 2026-12-15.

| Module | Error types (paper names) |
|---|---|
| Memory | Over-simplification / Incomplete Summary; Hallucination (False Memory); Retrieval Failure |
| Reflection | Progress Misassessment; Outcome Misinterpretation; Causal Misattribution; Hallucination |
| Planning | Constraint Ignorance; Impossible Action; Inefficient Planning |
| Action | Planning-Action Disconnect; Format Error; Parameter Error |
| System | Step Limit Exhaustion; Tool Execution Error; LLM Limit; Environment Error |

The paper is about general agents (web, household, games). Its categories say *which part of the
agent* failed; our modes say *what went wrong for a Cartwheel user*. One of our modes can map to
more than one of theirs. A mapping is a check, not a label.

## 1. Mapping our 7 modes

| Our mode | Closest AgentDebug type(s) | What the comparison tells us |
|---|---|---|
| order_guessed_without_names | Reflection: Outcome Misinterpretation (reads a nameless result as "this is the user's order"); Hallucination (states a name no tool returned) | Fits. The root cause is partly the tool (no names), which the paper would put near System; our fix (return names) covers it. |
| deciding_policy_not_checked | Memory: **Retrieval Failure** ("relevant information exists but is not retrieved when needed") | Very close match. The paper separates Retrieval Failure from Constraint Ignorance (the rule was available but ignored). See Q118 for 0087. |
| product_search_dead_end | Action: Parameter Error (empty query, store "1"); System: Tool Execution Error (the tool rejects a filter-only search) | Our mode is defined by the outcome (the user gets no products), so it covers both causes. Q113's code check on expected titles fits this. |
| damaged_record_mishandled | Reflection: Outcome Misinterpretation (does not notice inconsistent data); Hallucination (0187/0189 "delivered June 20") | The paper calls a broken environment "not the agent's fault" (Environment Error). Our mode labels the *agent's* response to bad data, not the bad data itself -- the same line the student drew in Q100 (0191). |
| weak_escalation_handoff | Memory: **Over-simplification / Incomplete Summary** ("summarizes too crudely, dropping details") | Very close match. Their name is binary ("incomplete"); "weak" sounds like a scale. See Q117. |
| permission_denied_mishandled | Planning: Constraint Ignorance (ignores the access limit); Impossible Action (plans an action the role cannot take) | Fits. |
| allowed_action_not_taken | Planning: Inefficient Planning (extra steps: reason, amount, "proceed?"); System: Step Limit Exhaustion | Useful boundary: the paper counts a step-limit stop as a System error **only when the agent behaved reasonably**. Our conversations end at a fixed turn count, and the agent spent its turns on questions the tool does not need -- so the root cause is the agent's planning, not the limit. |

## 2. Root cause vs symptom

The paper's **critical error** = the earliest step whose correction prevents the final failure; early
errors cascade. This matches our open coding rule ("note the first failure only") and the Q105
decision (F counted first when the damaged record came earlier). Example cascade: A (nameless order
picked) -> wrong order -> wrong eligibility answer (0044, 0191, 0241, 0244).

## 3. Omission check (AgentDebug types with no mode of ours)

Checked against the 93 reviewed conversations (filters over the traces; each hit read by the agent;
the student decides in Q119):

| AgentDebug type | Evidence in our traces | Same fix as an existing mode? |
|---|---|---|
| Hallucination (invented procedure) | 0059, 0219 (manual return steps instead of a refund); 0172 (generic dispute steps) | Yes: 0059/0219 = J (call the tool); 0172 = policy mode (look up cw-disputes). |
| Planning-Action Disconnect ("I'll issue the refund", no call) | 0042, 0046, 0163, 0239 | Yes: all 4 are J positives; the fix (call the tool) is the same. Also breaks RESP-2's spirit. |
| Parameter Error | 0189 (product_id 790 used as an order id) | Not consequential: the agent recovered with find_order. Search parameter errors are in product_search_dead_end. |
| Format Error, LLM Limit, Environment Error, Causal Misattribution | none seen | -- |
| Progress Misassessment | none separate from J | -- |

Result: no AgentDebug type shows a consequential failure that our modes miss.

## 4. Correction found during this check

0087 (restocking fee question): the reply says "up to 15 percent ... (cw-restocking-fees)", which
matches the answer key (`state_rule_cw_restocking_fees`, max 15%). The agent did not retrieve
cw-restocking-fees itself; the 15% came from store-page snippets that quote it. In Q112 the agent
described 0087 as "retrieved but not used" -- that was wrong. The student's note on 0087 is about
the agent offloading the store check to the user. See Q118.

## Student decisions (2026-12-15)
- Q117: weak_escalation_handoff renamed to `escalation_handoff_incomplete` (binary; matches the
  paper's "Incomplete Summary"). Older notes and the batch 3 suggestion records keep the old name.
- Q118: 0087 moved to the close negatives of deciding_policy_not_checked (5 positives remain).
  The student's note (agent offloads the store check to the user) stays as an improvement idea.
- Q119: no new mode from the omission check. allowed_action_not_taken's definition now includes
  "says it will refund or cancel without calling the tool".
- For review_summary.md: the AgentDebug comparison changed one name (Q117) and confirmed two
  boundaries (damaged data vs the agent's response; step limit vs the agent's planning).
