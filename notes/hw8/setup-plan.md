# HW8 setup plan (DRAFT, not agreed)

## What we have (checked 2026-12-20, offline and free)

| Item | State |
|---|---|
| Evaluation cases | 15: 14 capability, **1** regression (`e-006`). HW8 needs at least 2 regression cases |
| Modes in the cases | `allowed_action_not_taken` 5, `deciding_policy_not_checked` 5, `unsupported_policy_claim` 5 |
| Reference cases | 10 in `homework/module-5/hw8-reference-cases.patch`, 5 of them regression. Their IDs are the same as ours, so they need new IDs |
| Judge | `unsupported_policy_claim-v3`, frozen |
| API keys in `.env` | OpenAI and Anthropic set; **Together (for `glm-5.2`) missing** |
| Agent prompt | Contains the HW7 lookup rule (`85642de3f915`). The 15 cases were classified with the old prompt (`36cf593bec17`) |

## Size of one evaluation

A case that expects a refund runs 5 times; the others run once. (`e-005` expects a cancellation, but the
supplied code counts only refund checks as data changes, so it runs once.)

| Case set | Development case runs | Test case runs |
|---|---|---|
| Our 15 (not allowed: 1 regression case) | 23 | 8 |
| Our 15 + the 5 reference regression cases | 26 | 10 |
| Our 15 + all 10 reference cases | 33 | 16 |

With 26 case runs per evaluation, the 150-run search budget permits 5 candidates in Part D.

## Open decisions (student)

1. **Cases:** how to get a second regression case.
2. **Starting agent:** with or without the HW7 lookup rule.
3. **Models:** the development model and the three comparison models.
4. **Target failure mode** (Part A). Candidates from our data:
   - `allowed_action_not_taken`: 15 of 108 in the HW4 sample (14%);
   - `deciding_policy_not_checked`: 11 of 108 (10%);
   - `unsupported_policy_claim`: 90 of 500 reference predictions (18%); this is the handout's route with the
     reference judge.
   The HW4 numbers are sample fractions, not prevalence estimates, so do not compare them directly with the 18%.
5. **Part D method:** GEPA or the improve loop.

## Ideas from HW7

- Search with the store name: the query "return policy" misses the Juniper Home Goods page; with the store name
  the page comes first.
- The prompt rule "look up before you state a policy" was not always followed (support-0163, support-0249).
