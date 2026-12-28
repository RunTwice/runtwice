# 7. Targeted Race Window Amplification

**Target blind spot**
- Microsecond-scale thread/coroutine races (lock-order inversion, TOCTOU, cancel-vs-retry, stale async response overwrite, use-after-free) that naive `sleep` loops and normal load tests almost never hit reliably.

**LLM white-box synthesis**
- Read source code to pinpoint the exact pair of racing functions, shared state accesses, or async suspension points, rather than blindly stress-testing the whole app.

**First-choice open-source engines**
- Go 1.24+: stdlib `testing/synctest` (older `go.mod` targets on Go 1.26 need `GODEBUG=asynctimerchan=0`; `sync.Mutex` is not durably blocking for virtual-clock advancement)
- Python: `Frontrun` (thread & `asyncio` interleaving exploration + replay)
- Rust: `loom`, `shuttle` · JVM: `Fray`
- Linux x86_64 native binaries (zero-recompile, unprivileged): [`RunTwice/racepin`](https://github.com/RunTwice/racepin) (`ptrace` + `DR0–DR3` hardware-breakpoint delay, two-thread rendezvous barrier, and external hold with JSON receipts), alongside `bpftrace` (`uprobe`) and `rr` (deterministic record/replay).
- Paired fix verification: capture before-fails / after-passes runs using `RunTwice/racepin` JSON receipts (`verdict: "triggered"` proves the race breakpoint actually fired).

**Deterministic judge & anti-false-green**
- Never treat an unhit race window or an unexecutable old bytecode schedule on fixed code as `FIXED`.
- Distinguish **exact replay**, **semantic event-order replay**, and **bounded re-exploration** (`no_violation_found` within N schedules).
