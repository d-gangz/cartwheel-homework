# Part D: would I use the judge? (DRAFT for the student to edit)

Judge: `uninformative_response-v1`, gpt-4o-mini, frozen 2026-12-17.
Test: 40 held-out traces (20 Pass, 20 Fail). Positive class = Pass.

| | Judge says Pass | Judge says Fail |
|---|---:|---:|
| My label Pass (20) | 12 (TP) | 8 (FN: false alarm) |
| My label Fail (20) | 3 (FP: missed failure) | 17 (TN) |

- TPR = 12/20 = **0.60** (95% Wilson 0.39 - 0.78)
- TNR = 17/20 = **0.85** (95% Wilson 0.64 - 0.95)

## Decision: I would not use this judge

<!-- Student: this is your decision. Edit the reasons in your own words. -->

1. **Too many false alarms on good replies.** TPR 0.60 means that the judge flags 40% of the good
   replies as Fail (8 of 20). The interval (0.39 - 0.78) says that the true false-alarm rate can be
   anywhere from about 22% to 61%.
2. **A Fail from the judge is often wrong.** On test, the judge said Fail 25 times, and 8 of
   those (32%) were good replies. This share depends on how often the failure really happens:
   - at a 53% failure rate (my labels), about 29% of the judge's Fails are really Pass;
   - at a 20% failure rate, about 65% of the judge's Fails are really Pass.
   So a person must check every Fail, and the judge saves little work.
3. **It also misses some failures.** TNR 0.85 means that 15% of the real failures (3 of 20) get
   through as Pass, and the interval goes down to 0.64.
4. **A failure-rate estimate from it would be very uncertain.** The judge says Fail more often than
   the truth (about 64% against 53%). A correction with TPR and TNR divides by TPR + TNR - 1 = 0.45,
   and at the low ends of the intervals this goes down to about 0.03. The corrected rate would have
   a very wide range.
5. **The errors are systematic, not random.** The 8 false alarms are the same types that I saw on
   dev: a plain "cannot" or "I need the order ID" called a buried answer (027, 050, 097, 018), an
   opening "Yep" not counted as the answer (004), an order ID called an internal ID (001), and a
   staff answer called not direct (062, 063). The prompt already has rules for each of these, and
   gpt-4o-mini did not follow them. A third revision (v2) with more rules made it worse.

## What could make it usable (not done; for the report)

- A stronger judge model. Exploratory only: the same frozen prompt with gpt-6-luna gave test
  TPR 0.95 and TNR 1.00 (`notes/hw5/exploratory_gpt-6-luna_v1.json`). I saw this after the test
  run, so it needs a new version, a dev check and fresh test labels before I can trust it.
- A code check for the ID rules (F3, F6) instead of the model, and the model for the judgment
  rules only.
- More labeled traces: with 20 per class, each interval is about 0.4 wide.

## Disclosures

- I changed some labels after I saw the judge output (round 1, round 2, full screen of all 100).
- v1 changed the rules and the examples at the same time (Q164), so I cannot say which helped.
- Two revisions (v1, v2); I stopped because v2 was worse than v1 (Q171).
- The HW5 state is in `analysis/state_hw5`, not `analysis/state` (Q130).
