# 7. Deadlocks & Targeted Race Window Amplification

**Trigger**
- Suspected cross-transaction lock-order inversions (`AB-BA` / multi-hop cycles) or microsecond thread/async races (TOCTOU, cancel-vs-retry, stale response overwrite, teardown/use-after-free) that naive tests and `sleep` loops rarely reproduce.

**Minimal real experiment**
- **For lock-order concerns, consider piggybacking on existing tests:** before hand-auditing every call site, attach a temporary stack-native observer to the existing test suite (e.g., ORM/DB execution hooks, `database/sql` wrapper, JDBC proxy, or middleware) to record resource acquisition order per transaction/request lifetime, then check for cycles.
- Worked pattern (language-agnostic):
  ```text
  Concern:        Can two operations acquire resources in opposite orders?
  Existing tests: checkout and cancellation (already passing).
  Observer:       Record transaction ID and resource access order at the observed layer;
                  discard events outside a transaction lifetime.
  Observed:       checkout      tx-17  inventory -> order
                  cancellation  tx-42  order -> inventory
  Candidate:      Lock-order inversion exists in observed paths.
  Still unproven: Both operations can overlap on conflicting rows under
                  the supported database's actual locking semantics.
  Next:           Validate through the real application entry points.
  ```
- **Targeted race amplification:** for thread/async races, pinpoint the two racing accesses or suspension points in source, then run the native race detector or a deterministic scheduler/interleaving tool against the smallest reproducer.
- On Go 1.24+ virtual-clock tests, remember older `go.mod` targets on Go 1.26 require `GODEBUG=asynctimerchan=0`, and `sync.Mutex` is not durably blocking for virtual-clock advancement.

**Independent oracle**
- Record three distinct facts separately: (1) whether the target lock order or interleaving actually triggered, (2) whether the invariant violated, and (3) for fix verification, whether the fixed revision stays clean under the same interleaving.
- Distinguish `observed`, `candidate`, `confirmed` (reproduced via supported entry point), `inconclusive` (zero relevant events or broken hook), and `passed`.

**False-green & false-positive pitfalls**
- **Observation layer mismatch:** observing a locking clause in an ORM AST establishes application intent. It does not establish that the database executed or enforced that lock (an ORM may omit `FOR UPDATE` when compiling SQL for SQLite, and SQLite uses a single writer lock).
- **Double-counting hooks:** identify wrapper/adapter layers (e.g., async DB adapters around sync drivers), nested calls, retries, and duplicate hook registrations so one operation is recorded once. Deduplicate hook emissions, but preserve distinct retry attempts.
- **Bad event correlation:** group events strictly by transaction, request, or task lifetime; never stitch unrelated contexts into a fake cycle.
- **Cleanup & observer effect:** restore hooks, avoid changing transaction boundaries or timing unnecessarily, and delete temporary probe scripts (even on failure or timeout) after keeping the minimal reproducer.
- Never treat an unhit race window, zero observed lock events, or an unexecutable old schedule on fixed code as `FIXED`.
- Distinguish exact replay, semantic event-order replay, and bounded re-exploration (`no_violation_found` within N schedules).

**Ecosystem discovery**
- Run the language race detector, existing stress tests, and lightweight runner hooks first. If tighter scheduling control is needed, search GitHub for `deterministic concurrency scheduler <lang>`, `thread interleaving reproducer <os>`, or `deterministic record replay <os>`.
