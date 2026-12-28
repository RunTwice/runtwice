---
name: runtwice
description: Use when choosing what to test after a code change, getting faster feedback from a slow suite, covering many input combinations, or checking why passing tests miss regressions.
---

# RunTwice

Start with the user's question. Read the diff, the requirement, relevant tests and CI commands. State one observable behavior that must hold. Take the expected result from the contract, a known example or an independent reference.

## Rank by the next useful answer

When order matters, compare the available checks by the impact and likelihood of a regression they can uniquely expose, the clarity of a failure, and the extra time to get a result. Count setup and planning. Group checks that share a build. Prefer a cheap direct check over redundant coverage. Keep an expensive check near the front if it is the only way to catch a serious failure. Avoid invented scores. Checks at different stages (before vs after commit, first vs second attempt) can catch different failures even when their names look alike. If planning costs more than running a small suite, run the suite directly. For a long CI job, look inside the slowest stage for a focused early check. Keep independent work running while you decide.

## Pick a first check

- **Slow feedback.** Use the project's existing test filters or affected-target command. Use recent timings and prioritize checks that exercise the changed behavior directly. Include a nearby control. If shared code, configuration or unclear dependencies make the scope uncertain, widen it. See `runtwice map compose`.
- **Too many combinations.** Find a rule that holds across inputs. For example, reordering items must preserve the total under an order-independent discount. Use the project's property tests or generate a small set of valid inputs. Save a minimal counterexample with the expected result. See `runtwice map property`.
- **Green tests missed a bug.** Run the same test against the actual base and fix where possible. Check for the intended failure on the base, a pass on the fix and a passing control on both. For a suspected gap, try one plausible change with `runtwice patches faults.json --root . --test-cmd '<focused command>' --json`. Inspect the failing assertion. Keep a simulated fault distinct from a real regression.
- **Waiting for long system tests.** If a smaller experiment would change the decision, try a bounded state model (`runtwice map formal`), replay a controlled schedule (`runtwice map dst`), or compare work counts across representative data sizes (`runtwice map perf`). Recheck a model counterexample on the real implementation. Keep long-running checks for behavior outside the model.
- **Unsure how to test.** Browse `runtwice map` and load only the relevant card. Compare two equivalent implementations with `runtwice map differential` or check a workflow with `runtwice map e2e`. For a simulation receipt, `runtwice audit` checks reported counters only.

## Spend the budget where it helps

Use native tools directly when they answer the question. Run the chosen check and verify that the intended tests actually executed. If a failure explains the risk, capture the smallest reproducer before expanding the run. If it passes, use the remaining budget on a distinct uncovered behavior. Keep required CI checks intact.

Report the exact command, scope, elapsed time if measured, assertion and next check. Separate a confirmed failure from a test gap or an unverified hypothesis. Name skipped work, timeouts and missing evidence. A focused pass only covers what ran.
