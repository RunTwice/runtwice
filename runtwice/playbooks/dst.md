# 6. Submodule Deterministic Simulation (DST)

**Target blind spot**
- Rare state corruption under multi-step interleavings of timers, retries, network drops/reordering, and storage crashes/restarts that slow cluster tests take hours to reproduce—or never reproduce twice.

**LLM white-box synthesis**
- Extract a coupled state/storage/consensus submodule without altering production logic; generate minimal virtual-clock, fault-injection, and workload-driver harnesses around its real interface.

**First-choice open-source engines**
- Rust: `madsim`, `turmoil` (deterministic Tokio runtime + simulated network)
- Go: stdlib `testing/synctest` (deterministic virtual clock + goroutine bubbles)
- Python / TS lightweight stepping stone: `Hypothesis` `RuleBasedStateMachine` / `fast-check` model commands with explicit `advance_time` and `inject_fault` steps
- Linux multi-process / unmodified binary level: `Shadow` (network simulator), `Hermit` (deterministic Linux container)
- C++17 submodule DST (header-only kernel + anti-shadowing build auditor): [`RunTwice/subsim`](https://github.com/RunTwice/subsim) (isolated SplitMix64 PRNGs, `VirtualClock`, `FaultInjector`, `ResourceTracker`, 3-mode crash `SimDisk` including `TornWrite`, `SimNet`, delta-debugging shrinker, `-MMD` shim-shadowing rejection, and SHA-256 verified seed replay).

**Deterministic judge & anti-false-green**
- Split RNG streams (workload vs fault vs schedule), single-seed deterministic replay, and mandatory execution receipts (`executed_seeds > 0`, `sut_calls > 0`, `oracle_checks > 0`, `target_faults_hit > 0`).
- State the exact modeled crash/fault boundary honestly (e.g., atomic rollback vs torn writes).
