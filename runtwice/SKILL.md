---
name: runtwice
description: Use when choosing what to test after a code change, getting faster feedback from a slow suite, covering many input combinations, or checking why passing tests miss regressions.
---

# RunTwice

Start with the user's question. Read the diff, the requirement, relevant tests and CI commands. State one observable behavior that must hold, taken from the contract, a known example or an independent reference.

If a focused native test answers the question, run it, verify the intended cases executed, and stop if the question is settled. No CLI required.

## Pick a first check

- **Slow feedback.** Use existing test filters, affected-target commands, and recent timings. Rank by unique regression risk vs incremental time (including planning, builds, and fixtures). Keep shared builds together; do not spend a blocking planning turn ordering a short suite. Keep an expensive check early if it uniquely covers a serious risk. Keep independent work running. Widen scope when dependencies are uncertain. See `runtwice map compose`.
- **Cross-request, transaction, or lifecycle concern.** State a falsifiable invariant and observe existing tests with a temporary stack-native probe before building new fixtures (e.g., ORM/DB, middleware, or hook events). Verify the probe fires on a known event, correlate events strictly within one transaction/request/task lifetime, and clean up temporary files/hooks afterward (even on failure or timeout). See `runtwice map invariants` or `runtwice map concurrency`.
- **Large input space or competing implementations.** Constrain generators to valid domain inputs without excluding boundary values, supply an independent oracle, and let an existing ecosystem engine search and shrink. See `runtwice map property` or `runtwice map differential`.
- **Green tests missed a bug.** Run the same test against base and fix where possible (intended assertion failure on base, pass on fix, passing control on both). For a suspected gap, try one plausible change with `runtwice patches faults.json --root . --test-cmd '<focused command>' --json` and inspect the failing assertion. Keep simulated faults distinct from real regressions.
- **Waiting for long system tests.** Try a bounded state model (`runtwice map formal`), controlled replay (`runtwice map dst`), or work-count comparison (`runtwice map perf`). Recheck any model counterexample on the real implementation.
- **Other blind spots.** Browse `runtwice map` and load only the relevant card (`e2e`, `security`, `fuzz`, `compat`, `interop`, `usability`). For a simulation receipt, `runtwice audit` checks reported counters only.

## Verify evidence and report clearly

Zero relevant observations, an unverified observer, skipped tests, or an incomplete/crashing harness run is `inconclusive`, never `pass` (a reproducible target crash can be defect evidence even if the harness aborts). Distinguish `observed` behavior, `candidate` counterexamples, and `confirmed` defects reproduced through a supported public entry point (a fixed revision is only required when verifying a fix). Keep required CI checks intact.

Report the exact command, scope, elapsed time if measured, assertion/observation, and next check. Name skipped work, timeouts, and missing evidence.
