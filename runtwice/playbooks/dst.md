# 6. Submodule Deterministic Simulation (DST)

**Trigger**
- Rare state corruption across multi-step interleavings of timers, retries, network drops/reordering, and storage crashes/restarts that slow integration tests rarely reproduce twice.

**Minimal real experiment**
- Exercise the real state/storage/protocol submodule under a controlled virtual clock, seeded RNG, and explicit fault injection without rewriting production logic.
- Emit a structured JSON receipt and optionally run `runtwice audit receipt.json --min-seeds 100 --require-faults --json` to verify schema consistency, counter gates, repeated-run trace hashes, or sealed failure bundles (`--run` / `--replay`).

**Independent oracle**
- Assert linearizability, durability, crash-recovery consistency, and conservation laws after every fault/restart sequence, shrinking failures to minimal operation histories.

**False-green & false-positive pitfalls**
- `runtwice audit` validates only counters reported by the runner—it cannot independently prove the real SUT ran, the oracle was correct, or shims did not shadow production code.
- State the exact fault boundary honestly (e.g., atomic write vs torn writes, directory `fsync` modeled or omitted).

**Ecosystem discovery**
- Check existing simulation harnesses and test fakes first. Otherwise search GitHub for `deterministic simulation testing <lang>`, `virtual clock fault injection <lang>`, or `crash consistency simulator <lang>`.
