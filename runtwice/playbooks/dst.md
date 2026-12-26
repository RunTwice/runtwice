# 6. Submodule Deterministic Simulation (DST)

**Target blind spot**
- Rare state corruption under multi-step interleavings of timers, retries, network drops/reordering, and storage crashes/restarts that slow cluster tests take hours to reproduce—or never reproduce twice.

**LLM white-box synthesis**
- Extract a coupled state/storage/consensus submodule without altering production logic; generate minimal virtual-clock, fault-injection, and workload-driver harnesses around its real interface.
- Emit a small cross-language `receipt.json` (`executed_seeds`, `sut_calls`, `oracle_checks`, `total_faults`, optional `fault_sites`, `sample_trace_hashes`) so `runtwice dst` enforces anti-false-green checks regardless of language.

**First-choice open-source engines (use native runtime simulators per language)**
- **C++17 (submodule)**: [`RunTwice/subsim`](https://github.com/RunTwice/subsim) (8 headers, `SplitRng`, `VirtualClock`, 3-mode crash `SimDisk` with `TornWrite`, `SimNet`, `ddmin` shrinker, `-MMD` anti-shadowing build auditor, and `receipt.json` natively compatible with `runtwice dst audit`).
- **Rust**: `tokio-rs/turmoil`, `madsim-rs/madsim` (deterministic Tokio/network/runtime replacement).
- **Go**: stdlib `testing/synctest` (virtual clock + goroutine bubble deadlock detection).
- **Java / JVM**: `OpenDST` (`pingidentity/opendst`, JDK ClassFile API + Java Agent + virtual threads), `Tickloom` (`unmeshjoshi/tickloom`), `Fray` (JVM thread interleaving).
- **Python**: `detloop` (custom `asyncio` event loop with virtual time, network partitions, crashes, and seed replay), or `Hypothesis` `RuleBasedStateMachine` for synchronous models.
- **TypeScript / Node.js**: `Chronos` (`sx4im/chronos`), `Determined` (`glideapps/determined`), or `fast-check` model commands.
- **Whole-process / binary level**: `Shadow` (unmodified binary network simulator), `SimGrid` (distributed/MPI simulation), `Hermit`, or commercial `Antithesis`.

**Deterministic judge & anti-false-green**
- Use `runtwice dst` as the single cross-language verification gate (zero extra SDKs to maintain):
  - `runtwice dst audit receipt.json --min-seeds 100 --require-faults --require-fault-site disk.pwrite --json` — rejects `executed_seeds < min_seeds`, `sut_calls == 0`, `oracle_checks == 0`, unhit required fault sites, counter mismatches, and boolean/duplicate-key JSON trickery.
  - `runtwice dst run --cmd '...' --sut <path> --driver <path> --require-faults --determinism-check --bundle-out failure_bundle.json --json` — unlinks stale receipts before running, runs twice to verify identical `sample_trace_hashes`, and SHA-256 seals SUT + driver files on failure.
  - `runtwice dst replay --bundle failure_bundle.json --json` — distinguishes `REPRODUCED_VERIFIED`, `TRACE_HASH_MISMATCH`, `NOT_REPRODUCED_NONDETERMINISTIC`, `REPRODUCED_DRIFTED_INPUTS`, `FALSE_GREEN_REJECTED` (catches agents that "fix" bugs by dropping assertions or skipping SUT calls!), and `NOT_REPRODUCED_AFTER_CHANGE`.
- State the exact modeled crash/fault boundary honestly (e.g., atomic rollback vs torn writes; whether directory `rename`/`fsync_dir` is modeled).
