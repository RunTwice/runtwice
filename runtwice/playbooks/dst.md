# 6. Submodule Deterministic Simulation (DST)

**Trigger**
- Rare state corruption across multi-step interleavings of timers, expirations, cleanup tasks, retries, partial successes, lost acknowledgements, network drops/reordering, and storage crashes/restarts that slow integration tests rarely reproduce twice.

**Minimal real experiment**
- Exercise the real state/storage/protocol submodule under a controlled virtual clock, seeded RNG, and explicit fault injection while keeping production logic intact.
- **Virtual time & lifecycle check (shortcut: `runtwice map temporal`):** Advance a virtual clock across TTL boundaries, retry backoffs, and background cleanup jobs so waiting tasks and scheduled sweeps interact deterministically in milliseconds instead of minutes.
- **Partial success & recovery check (shortcut: `runtwice map recovery`):** Interrupt writes between state commit and acknowledgement, drop delete/update replies, or restart after partial persistence, then inspect whether indexes, caches, and durable storage converge to a consistent state.
- Emit a structured JSON receipt and optionally run `runtwice audit receipt.json --min-seeds 100 --require-faults --json` to verify schema consistency, counter gates, repeated-run trace hashes, or sealed failure bundles (`--run` / `--replay`).

**Independent oracle**
- Assert the module's actual contract invariants—such as durability, crash-recovery consistency, conservation laws, or ordering guarantees when promised—after each fault/restart sequence, shrinking failures to minimal operation histories and replaying the failing seed on the real entry point.

**False-green & false-positive pitfalls**
- `runtwice audit` validates only counters reported by the runner—independently verify that the real SUT ran, the oracle checked business state, and shims left production code unshadowed.
- State the exact fault boundary honestly (e.g., atomic write vs torn writes, directory `fsync` modeled or omitted).
- Zero hit faults at the targeted interruption point leave that recovery path `inconclusive`.

**When to combine, switch, or stop**
- Combine virtual time and fault injection with a stateful reference model (`runtwice map property`) so every post-recovery state is checked against the contract, and replay any minimal failing sequence through the real service.
- Start with a single targeted interruption test (for example, disconnecting between two writes) before building a full simulator if a small harness already reaches the risk. Stop broad seeding once a minimal reproducible seed is saved or the declared fault budget completes with `no_violation_observed`.

**Ecosystem discovery**
- Check existing simulation harnesses, fake clocks, and test seams first. Otherwise search GitHub for `deterministic simulation testing <lang>`, `virtual clock fault injection <lang>`, or `crash consistency simulator <lang>`.
