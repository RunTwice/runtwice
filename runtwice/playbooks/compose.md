# What should I run or write next?

**Trigger**

You are reviewing a change, checking a module for blind spots behind passing tests, facing a slow suite, or deciding where the next unit of testing effort earns the most value.

**Minimal real experiment**

Use this loop to reallocate testing effort as evidence arrives:

1. **Orient on default delivery.** Identify how users actually run the system (container, compose, config defaults, entry routes) and tag candidate paths as `default`, `optional`, `test-only`, or `unknown`. In a one-shot review, summarize your default scope in three short lines (primary targets, deferred items, how to redirect) and begin immediately.
2. **Compose a focused check across six dimensions.** Combine project-native tools freely instead of adding dozens of similar happy-path tests:
   ```text
   behavior (core user promise on the default path)
     -> inputs / action sequences (boundary values, legal multi-step sequences, constrained pairs)
     -> state perturbation (rollback, retry, expiry, concurrent edit, lost ack, restart)
     -> independent oracle (tiny model, conservation law, metamorphic relation, contract)
     -> downstream observation point (real outgoing request, cache/peer reader, visible state)
     -> mutation check (verify one plausible mistake fails the target assertion)
   ```
3. **Rank the next investment by leverage.** Weigh each candidate across six practical criteria:
   | Dimension | Question to answer |
   | --- | --- |
   | Risk value | How costly is a failure on a real user path? |
   | New coverage | What failure mode can this catch that existing tests leave open? |
   | Oracle strength | Is there a reliable, independent way to judge correctness? |
   | State reachability | Can the setup actually reach the risky state? |
   | Reuse | Can existing fixtures, suites, or local harnesses carry this check? |
   | Feedback cost | How much time does it take to write, build, run, and maintain? |
4. **Reassess after each result.** Keep required CI intact. Group independent quick checks together, and move to the next highest-leverage risk as soon as a check settles its question.

**Worked routing examples (different first results -> different next steps)**

- **Missed trigger (repair reachability first).** A retry-after-timeout test finishes green, and a quick check shows the timeout hook recorded zero hits. Raising the iteration count teaches nothing new; tighten the trigger condition or confirm the hook fires on a known event before interpreting the result.
- **Row check passed, consumer still open.** A rollback test confirms the database row reverted to the previous provider and stays green. The high-leverage next step is asserting what the next real workflow request actually calls and bills (downstream consumer check), then escalating to random edit sequences if ordering remains uncertain.
- **Confirmed counterexample vs clean high-risk path.**
  - When a cold-vs-fresh reader check diverges, shrink the sequence, replay through a supported public entry point, confirm it is not a documented difference, and land the minimal regression test in the target repository.
  - When the core default path holds across targeted checks (with verified execution and trigger hits), record `no_violation_observed` with scope and command. An honest, repeatable clean verdict on a high-risk path is as valuable as finding a defect.

**When reordering existing tests pays off**

If a 22-second test group runs before a 20-minute group, moving the long group first saves at most 22 seconds when only that group fails; a 23-second blocking planning turn consumes the entire gain. Run cheap suites together, and focus planning effort on designing higher-leverage checks for high-risk paths.

**Independent oracle**

Compare the same input and documented rule across base and fix (or baseline and a targeted injected mistake). Keep a neighboring control passing on both revisions. Label simulated faults separately from real regressions.

| Test suite | Broken revision or injected mistake | Intact implementation |
| --- | --- | --- |
| Existing tests | A pass identifies a possible gap | Must pass |
| With the new regression test | Expect a failure at the target assertion | Must pass |

**False-green and false-positive pitfalls**

Track executed tests, reached triggers, and actual oracle checks separately. Zero relevant observations, skipped tests, unverified probes, or incomplete harness runs leave the question `inconclusive`. Name what remains deferred or untested, and keep distinct attempts and transaction boundaries separated rather than merging them by name alone.

**Ecosystem discovery**

Inspect existing test filters, dependency graphs, CI timings, and fixture helpers first. For focused method guidance, load only what you need: `runtwice map property` (alias `stateful` or `combinatorial`), `runtwice map differential` (alias `metamorphic` or `consistency`), `runtwice map invariants` (alias `semantic`), `runtwice map concurrency` (alias `history`), `runtwice map dst` (alias `temporal` or `recovery`), `runtwice map formal`, `runtwice map perf`, or `runtwice map mutation`.
