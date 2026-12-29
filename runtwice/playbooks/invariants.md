# 4. Stateful Faults, Conservation Laws & Seam Leaks

**Trigger**
- Code manages transactions, refcounts, temp files, locks, retries, caches, or multi-service seams where happy-path tests stay green while global invariants silently break or mid-flight failures corrupt state.

**Minimal real experiment**
- Translate the user's plain-language worry into a falsifiable global invariant (conservation law, idempotency, cleanup ledger, resource ordering, or state-transition rule).
- Reuse existing tests before building heavy fixtures: attach a temporary, stack-native runtime observer (ORM/DB events, HTTP/RPC middleware, or test hooks) over the existing suite to record real execution trajectories across tests.
- Replace internal mocks with the smallest real seam (temp filesystem, embedded DB, loopback server, or ephemeral container) and interrupt dangerous boundaries (after write / before ack, timeout + client retry, partial failure).

**Independent oracle**
- Assert global invariants and post-failure cleanup ledgers in addition to return codes: balances preserved, zero orphan temp files/rows, handles/tasks back to baseline, idempotent retry outcomes.
- Use consistent evidence states when reporting:
  - `inconclusive` — no relevant observation, check never ran, unverified observer, or incomplete/crashed test harness.
  - `observed` — target behavior recorded, no violation proven yet.
  - `candidate` — possible violation found; still needs supported-entry verification.
  - `confirmed` — real violation reproduced through a supported public entry point under valid config (a fixed revision is only needed to verify a fix).
  - `passed` — valid, non-empty checks executed within the stated scope with zero violations.

**False-green & false-positive pitfalls**
- **Zero-observation false greens:** track executed tests, relevant events, and actual checks separately; zero relevant events is `inconclusive`, never `pass`.
- **Unverified observer:** confirm the temporary probe actually records a known target event before trusting a clean run.
- **Observer effect:** avoid altering timing, connections, transaction boundaries, or exception propagation inside hooks.
- **Temp-file & hook hygiene:** write temporary probes to isolated paths, restore hooks/state after the run, and clean up self-created artifacts (even on failure or timeout) while keeping minimal reproducer evidence.
- **Harness vs target crashes:** a test-runner crash is usually `inconclusive`; a reproducible crash in the system under test itself can be defect evidence.
- Mocking the seam you intend to verify hides wiring, config, serialization, and ordering bugs. Prove injected faults actually fired (`faults_hit > 0`); an unhit fault yields `inconclusive`.

**Ecosystem discovery**
- Reuse existing test fixtures, runner hooks, and compose definitions first. When real dependencies or network faults are needed, search for `ephemeral container test harness <lang>` or `fault-injecting proxy <protocol>`.
