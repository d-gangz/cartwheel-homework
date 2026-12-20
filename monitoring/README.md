# Monitoring result: `unsupported_policy_claim`

Three runs of the same 50 scenarios stand in for three periods. Each run has its own random sample of 10
conversations. The threshold is 15%.

| | `before` | `after` (same agent) | `improved` (one new prompt rule) |
|---|---|---|---|
| Random sample marked Fail | 2 of 10 | 2 of 10 | 1 of 10 |
| Corrected failure rate | 18.9% | 18.9% | 6.1% |
| 95% interval | 0% to 58% | 0% to 58% | 0% to 37% |
| Above the threshold? | Yes | Yes | No |

![Corrected failure rate per run](prevalence.svg)

## 1. Did the corrected failure estimate move between the two periods?

Not between `before` and `after`: it stayed at 19%. It moved from 19% to 6% in the `improved` run, after I
added a prompt rule to look up a policy before stating it.

## 2. Do the intervals support a conclusion, or is the result uncertain?

The result is still uncertain. The intervals are wide and they overlap. In the `improved` run the true rate can
be anywhere from 0% to 37%, so I cannot say that it is below the 15% threshold.

## 3. What did the risk groups reveal that the random estimate did not?

The random sample tells us how often the agent has this failure. The risk groups give more color: more failures
to read. In the `improved` run the random sample found one failure (support-0163). The risk groups found two more:
support-0249, which failed in all three runs, and support-0060.

## 4. What action should happen if the estimate crosses the threshold?

Read the flagged traces to find out what is happening. Add the confirmed failures to the Homework 6 evaluation
cases, fix the prompt or the agent, and run the cases to check the fix.

## Limit of this judge

The judge checks a claim only against the policies that the agent retrieved. In the `improved` run it passed
support-0212, where the agent said 30 days from the general policy, but the store allows 14 days.
