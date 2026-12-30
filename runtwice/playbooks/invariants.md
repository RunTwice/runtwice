# 4. Stateful Faults, Conservation Laws & Seam Leaks

**Trigger**
- Code spans transactions, caches, refcounts, temp files, locks, retries, or multi-module workflows where unit tests pass on stored rows or return codes while downstream consumers observe stale, inconsistent, or leaked state.

**Minimal real experiment**
- Translate the user's plain-language worry into a falsifiable business invariant (conservation law, idempotency, cleanup ledger, resource ordering, or state-transition rule).
- **Downstream consumer check (shortcut: `runtwice map semantic`):** After a write, rollback, or config change, inspect what the real downstream consumer actually observes and emits (outgoing provider request, effective parameters, routing choice, usage accounting, or visible API state)—rather than stopping at the database row or return code.
- Reuse existing tests before building heavy fixtures: attach a temporary, stack-native runtime observer (ORM/DB events, HTTP/RPC middleware, or test hooks) over the existing suite to record real execution trajectories across tests.
- Replace internal mocks with the smallest real seam (temp filesystem, embedded DB, loopback server, or ephemeral container) and interrupt dangerous boundaries (after write / before ack, timeout + client retry, partial failure).

**High-yield seam & state blind spots**

| Pattern | What to check directly |
| --- | --- |
| Exception / rollback atomicity | After validation failure or raised error, check whether in-memory maps, caches, registries, or side effects were mutated and left behind |
| Downstream consumer verification | After a write or rollback, assert what the real downstream consumer receives, routes, bills, or renders—not only the stored row |
| Shared lookup tables across items | Check whether a shared set, cache, or registry across distinct entries causes cross-talk or polarity inversion when names overlap |
| Inheritance / override removal | When a subclass or local override disables an inherited capability (`None` or empty set), verify it disappears from active dispatch tables instead of failing at runtime |

**Independent oracle**
- Assert global invariants, downstream consumer behavior, and post-failure cleanup ledgers in addition to return codes: balances preserved, zero orphan temp files/rows, handles/tasks back to baseline, idempotent retry outcomes.
- Use consistent evidence states when reporting:
  - `candidate` — possible violation observed; still awaiting replay through a supported public entry point.
  - `confirmed` — real violation reproduced through a supported public entry point under valid config.
  - `no_violation_observed` — valid, non-empty checks executed on the stated scope with triggers hit and zero violations (a high-value result in its own right on core paths).
  - `blocked` — required dependency, credential, or environment capability is unavailable.
  - `inconclusive` — zero relevant observations, check never ran, unverified observer, or incomplete/crashed test harness.

**False-green & false-positive pitfalls**
- **Zero-observation false greens:** track executed tests, relevant events, and actual checks separately; zero relevant events is `inconclusive`.
- **Unverified observer:** confirm the temporary probe actually records a known target event before trusting a clean run.
- **Observer effect:** preserve timing, connections, transaction boundaries, and exception propagation inside hooks.
- **Temp-file & hook hygiene:** write temporary probes to isolated paths, restore hooks/state after the run, and clean up self-created artifacts (even on failure or timeout) while keeping minimal reproducer evidence.
- **Harness vs target crashes:** a test-runner crash is usually `inconclusive`; a reproducible crash in the system under test itself can be defect evidence.
- Prove injected faults actually fired (`faults_hit > 0`); an unhit fault yields `inconclusive`.

**When to combine, switch, or stop**
- Combine downstream consumer assertions with generated action sequences (`runtwice map property`), rollback/retry perturbations, and a targeted mutation (`runtwice patches`) to verify the consumer assertion catches stale publishing.
- Switch to `runtwice map concurrency` if overlapping requests break the invariant, or to `runtwice map dst` for virtual-time expiry and crash recovery.

**Ecosystem discovery**
- Reuse existing test fixtures, runner hooks, and compose definitions first. When real dependencies or network faults are needed, search for `ephemeral container test harness <lang>` or `fault-injecting proxy <protocol>`.
