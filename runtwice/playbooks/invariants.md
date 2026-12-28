# 4. Stateful Faults, Conservation Laws & Seam Leaks

**Trigger**
- Code manages transactions, refcounts, temp files, locks, retries, caches, or multi-service seams where happy-path mocked unit tests stay green while mid-flight failures corrupt state or leak resources.

**Minimal real experiment**
- Replace internal mocks with the smallest real seam (temp filesystem, embedded DB, loopback server, or ephemeral container) and interrupt dangerous boundaries (after write / before ack, timeout + client retry, partial failure).

**Independent oracle**
- Assert post-failure conservation laws and cleanup ledgers in addition to return codes: balances preserved, zero orphan temp files/rows, handles/goroutines/tasks back to baseline, idempotent retry outcome.

**False-green & false-positive pitfalls**
- Mocking the seam you intend to verify hides wiring, config, serialization, and ordering bugs.
- Prove injected faults actually fired (`faults_hit > 0`); an unhit fault yields `inconclusive`.

**Ecosystem discovery**
- Reuse existing integration fixtures or compose definitions first. When real dependencies or network faults are needed, search for `ephemeral container test harness <lang>` or `fault-injecting proxy <protocol>`.
