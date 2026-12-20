# HW8 progress: improve the agent, then compare accuracy and cost

Handout: `homework/module-5/hw8.md`. Starter code: `optimize/`.
Same file pattern as earlier homework: this file = decisions, milestones, Learning Q&A, checklist.

**Working agreement (all homework):** [../working-agreement.md](../working-agreement.md)
**Setup plan (draft):** [setup-plan.md](setup-plan.md)

**Status (2026-12-20): setup phase.** The overview is given. No decision is made, and no paid run is done.

## Quick recap (read this first)

- **Goal of HW8:** fix one recurring failure, then compare agent configurations by accuracy **and** cost.
- **Agent configuration:** one exact combination of code, prompt and model.
- **Development cases:** used while we change the agent, as often as we want.
- **Test cases:** hidden until the final configuration is saved, then run once. They show if the improvement is
  real, or only fits the development cases.
- **Three layers to change:** prompt, tool, harness (for example retrieval).
- **Frontier:** the configurations that no other configuration beats on both accuracy and cost.

## Decisions

None yet. The open decisions are in [setup-plan.md](setup-plan.md).

## Rules that are easy to break

- Never run a test case before the final configuration is saved.
- Never edit `eval_cases/`, `tests/`, `analysis/state/judges/` or `optimize/state/` after `optimize.prepare`.
  New cases must go in **before** it.
- The split, the budget and the model selection cannot change after `optimize.prepare`.
- Show the model, case runs and judge calls before each paid run, and wait for approval.

## Learning Q&A

## Checklist (handout deliverables)

- [ ] Preparation: at least 2 regression and 2 capability cases
- [ ] Preparation: models, prices and price date in `optimize/config.json`; model check passes
- [ ] Preparation: `optimize/state/split.json` and `search_budget.json` committed
- [ ] Part A: `optimize/results/target.json`
- [ ] Part B: starting result and `optimize/state/starting_version.json`
- [ ] Part C: one prompt, one tool and one harness change in `optimize/results/manual.csv`
- [ ] Part D: one automated method (GEPA or improve loop), with its records
- [ ] Part E: final configuration saved (`optimize/state/final_version.json`)
- [ ] Part F: `optimize/state/test_plan.json` and `optimize/results/frontier.csv`
- [ ] Video, no more than 5 minutes (student)
