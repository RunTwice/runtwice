# 7. Targeted Race Window Amplification

**Trigger**
- Suspected microsecond thread or async races (TOCTOU, lock-order inversion, cancel-vs-retry, stale response overwrite, teardown/use-after-free) that naive `sleep` loops rarely reproduce.

**Minimal real experiment**
- Pinpoint the two racing accesses or suspension points in source, then run the native race detector or a deterministic scheduler/interleaving tool against the smallest reproducer.
- On Go 1.24+ virtual-clock tests, remember older `go.mod` targets on Go 1.26 require `GODEBUG=asynctimerchan=0`, and `sync.Mutex` is not durably blocking for virtual-clock advancement.

**Independent oracle**
- Record three distinct facts separately: (1) whether the target interleaving/breakpoint actually triggered, (2) whether the invariant violated, and (3) whether the fixed revision stays clean under the same interleaving.

**False-green & false-positive pitfalls**
- Never treat an unhit race window or an unexecutable old schedule on fixed code as `FIXED`.
- Distinguish exact replay, semantic event-order replay, and bounded re-exploration (`no_violation_found` within N schedules).
- Optimized builds (`-O3` / stripped symbols) can hide debug locations; report platform or symbol limits honestly.

**Ecosystem discovery**
- Run the language race detector and existing stress tests first. If tighter scheduling control is needed, search GitHub for `deterministic concurrency scheduler <lang>`, `thread interleaving reproducer <os>`, or `deterministic record replay <os>`.
