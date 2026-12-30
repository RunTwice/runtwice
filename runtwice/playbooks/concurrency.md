# 7. Deadlocks & Targeted Race Window Amplification

**Trigger**
- Suspected cross-transaction lock-order inversions (`AB-BA` / multi-hop cycles), microsecond thread/async races (TOCTOU, cancel-vs-retry, stale response overwrite, teardown/use-after-free), or concurrent edits whose combined operation history may violate ordering guarantees.

**Minimal real experiment**
- **Lock-order observation on existing tests:** Before hand-auditing every call site, attach a temporary stack-native observer to the existing test suite (e.g., ORM/DB execution hooks, `database/sql` wrapper, JDBC proxy, or middleware) to record resource acquisition order per transaction/request lifetime, then check for cycles.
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
- **Targeted race amplification:** Pinpoint the two racing accesses or suspension points in source, then run the native race detector or a deterministic scheduler/interleaving tool against the smallest reproducer.
- **Operation history checking (shortcut: `runtwice map history`):** When multiple clients read and write concurrently, record invoke/return timestamps, arguments, and responses, then check whether the history satisfies the promised ordering contract (linearizability, serializability, or atomic read-your-writes) rather than inspecting only single requests.
- On Go 1.24+ virtual-clock tests, remember older `go.mod` targets on Go 1.26 require `GODEBUG=asynctimerchan=0`, and `sync.Mutex` is not durably blocking for virtual-clock advancement.

**Independent oracle**
- Record three distinct facts separately: (1) whether the target lock order or interleaving actually triggered, (2) whether the business invariant or ordering history violated, and (3) for fix verification, whether the fixed revision stays clean under the same interleaving.
- Distinguish `confirmed` (reproduced via supported entry point), `no_violation_observed` (within tested schedules with verified trigger hits), `blocked`, and `inconclusive` (zero relevant events or broken hook).

**False-green & false-positive pitfalls**
- **Observation layer mismatch:** observing a locking clause in an ORM AST establishes application intent rather than database enforcement (for example an ORM may omit `FOR UPDATE` on SQLite).
- **Double-counting hooks:** identify wrapper/adapter layers, nested calls, retries, and duplicate hook registrations so each operation is recorded once while keeping distinct retry attempts separate.
- **Bad event correlation:** group events strictly by transaction, request, or task lifetime; keep unrelated contexts separate.
- **Cleanup & observer effect:** restore hooks, preserve transaction boundaries and timing, and delete temporary probe scripts (even on failure or timeout) after keeping the minimal reproducer.
- An unhit race window, zero observed lock events, or an unexecutable old schedule leaves the fix unverified (`inconclusive`).
- Distinguish exact replay, semantic event-order replay, and bounded re-exploration (`no_violation_observed` within N schedules).

**When to combine, switch, or stop**
- Pair deterministic interleaving with downstream business invariants (`runtwice map invariants`) so a race that breaks semantic state is caught even without a crash.
- Switch to `runtwice map dst` when timers, retries, or crash recovery also participate in the interleaving. Stop exploring once a minimal reproducible interleaving is confirmed and saved as a regression test.

**Ecosystem discovery**
- Run the language race detector, existing stress tests, and lightweight runner hooks first. If tighter scheduling control or history checking is needed, search GitHub for `deterministic concurrency scheduler <lang>`, `linearizability checker <lang>`, `thread interleaving reproducer <os>`, or `deterministic record replay <os>`.
