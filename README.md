# RunTwice

**White-box LLM synthesis x Deterministic open-source judges.**

Coding agents write code fast, yet verification usually stops at mock-heavy unit tests and happy-path integration checks. RunTwice brings 10 high-leverage systems-verification paradigms to coding agents while keeping maintenance minimal: **use mature open-source engines directly** (`z3-solver`, `Quint`, `Schemathesis`, `Hypothesis`, `fast-check`, `go test -fuzz`, `testing/synctest`, `Frontrun`, `loom`, `madsim`, `mutmut`, `Stryker`, `hyperfine`, `buf`, `Toxiproxy`), and rely on RunTwice's tiny pure-stdlib core only for on-demand playbooks, local environment truth (`doctor`), cross-language semantic fault sandboxing (`run patches`), anti-noise latency pairing (`compare`), independent verdicts (`check`/`verify`), and cost-tiered blueprints (`blueprint`).

## The 10 Verification Paradigms (On-Demand Map)

Run `python3 -B -m runtwice guidance` to list the map, or `python3 -B -m runtwice guidance <topic>` to read one card on demand:

| # | Topic | Silent failure mode ordinary tests miss | LLM synthesizes | First-choice OSS / judge |
| --- | --- | --- | --- | --- |
| 1 | `fuzz` | Deep guarded parser / OpenAPI crashes & 5xx | Gate-breaking seeds from branch guards | `go test -fuzz`, `Schemathesis`, `Atheris`, `cargo-fuzz` |
| 2 | `differential` | **Silent wrong results** across paths/backends | Equivalent request pairs hitting distinct paths | Native diff tests + `Hypothesis` / `rapid` / `check` |
| 3 | `formal` | State deadlocks, ACL/arithmetic edge leaks | Throwaway Z3 / Quint / TLA+ specs + real repro | `z3-solver`, `Quint`, `TLC` / `Apalache`, `CrossHair` |
| 4 | `invariants` | Over-mocked seams, broken idempotency, leaks | Internal conservation laws & fault points | `Testcontainers`, `Toxiproxy`, handle/state ledgers |
| 5 | `mutation` | **False-green tests** on changed business logic | 2-5 high-semantic business fault patches | `runtwice run patches`, `mutmut`, `Stryker`, `cargo-mutants` |
| 6 | `dst` | Multi-step timer/retry/crash corruption | Extracted submodule harness + fault schedule | [`subsim`](https://github.com/RunTwice/subsim), `madsim`, `testing/synctest`, `Shadow`, `Hermit` |
| 7 | `concurrency` | Microsecond thread/async race windows | Suspected racing function/suspension pairs | [`racepin`](https://github.com/RunTwice/racepin), `testing/synctest`, `Frontrun`, `loom`, `Fray`, `rr` |
| 8 | `perf` | 100x skewed-input cliffs & N+1 amplification | Pathological skewed inputs from cost/loop code | `hyperfine`, `runtwice compare`, deterministic work counters |
| 9 | `compat` | Old persisted data / rolling upgrade breaks | Schema/wire diff bridge snapshots | `buf`, `jsonschema`, `git worktree` / `runtwice.prepare` |
| 10 | `interop` | Edge encodings from other tools, 429/503 glitches | Cross-engine edge files & fault-proxy rules | `Toxiproxy`, `DuckDB`/`PyArrow`, independent parsers |

Plus `compose` (cost-tiered OSS-first tailoring) and `property` (`Hypothesis` / `fast-check` / `rapid` / `proptest` shrinking).

## Companion Standalone Engines

When no mature open-source engine covers a systems verification gap, we publish focused standalone tools under the [`RunTwice`](https://github.com/RunTwice) org (auto-probed by `runtwice doctor`):

- [`RunTwice/racepin`](https://github.com/RunTwice/racepin) (Rust, Linux x86_64) — Unprivileged, zero-recompile thread race window amplifier and two-point rendezvous barrier (`ptrace` + `DR0–DR3` hardware breakpoints, ELF/DWARF `file:line`, JSON receipts).
- [`RunTwice/subsim`](https://github.com/RunTwice/subsim) (C++17 header-only + stdlib Python CLI) — Clean-room submodule Deterministic Simulation Testing (DST) kernel (`SplitRng`, `VirtualClock`, `FaultInjector`, `ResourceTracker`, 3-mode crash `SimDisk` with `TornWrite`, `SimNet`, delta-debugging shrinker, `-MMD` anti-shadowing build auditor, and SHA-256 verified seed replay).

## Quick start (Python 3.10+ stdlib only)

Install as a CLI tool (zero third-party runtime dependencies):

```sh
uv tool install git+https://github.com/RunTwice/runtwice
# or: pip install git+https://github.com/RunTwice/runtwice
```

Or run directly from a checkout without installing:

```sh
# 1. Inspect local runtimes, project venvs, and actually installed OSS tools (zero static guesses)
python3 -B -m runtwice doctor .

# 2. Read one on-demand playbook
python3 -B -m runtwice guidance compose

# 3. Verify green tests actually kill 2-5 LLM-authored semantic faults (works on ANY language)
python3 -B -m runtwice run patches faults.json --root . --test-cmd '<your-test-cmd>' --json

# 4. Run cost-tiered project checks (fast / gate / soak) with first-failure bundle capture
python3 -B -m runtwice blueprint run .runtwice/blueprint.json --tier fast --save-failures .runtwice/failures

# 5. Install the thin (~20-line) skill into the current project
python3 -B -m runtwice setup --client project --dry-run
```

## Check one observation or verify a paired fix

```sh
echo '{"basis":"Empty queue has size zero","rule":{"kind":"exact","expected":0},"observed":0}' | python3 -B -m runtwice check - --json
python3 -B -m runtwice verify examples/racekit --before examples/racekit/before --after examples/racekit/after
```

See [bridges, sandboxes, and blueprints](docs/bridges.md), [single checks](docs/check.md), [oracle](docs/oracle.md), [paired verification](docs/verify.md), and [source preparation](docs/prepare.md).
