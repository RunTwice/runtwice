<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
    <img alt="RunTwice" src="assets/logo-light.svg" width="260">
  </picture>
</p>

<p align="center">
  <strong>White-box LLM synthesis × deterministic open-source judges.</strong><br>
  10 systems-verification paradigms for coding agents — zero third-party runtime dependencies.
</p>

<p align="center">
  <a href="https://github.com/RunTwice/runtwice/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/RunTwice/runtwice/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://github.com/RunTwice/runtwice/releases"><img alt="Release" src="https://img.shields.io/github/v/release/RunTwice/runtwice"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-blue.svg"></a>
  <img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B%20stdlib%20only-0284c7">
</p>

<p align="center">
  <img src="assets/architecture.svg" alt="RunTwice Verification Architecture" width="820">
</p>

> Using an AI coding agent? Point it at [`llms.txt`](llms.txt) or install the thin skill via `runtwice setup --client project`.

Coding agents write code fast, yet verification usually stops at mock-heavy unit tests and happy-path integration checks. RunTwice brings 10 high-leverage systems-verification paradigms to coding agents while keeping maintenance minimal: **use mature open-source engines directly** (`z3-solver`, `Quint`, `Schemathesis`, `Hypothesis`, `fast-check`, `go test -fuzz`, `testing/synctest`, `Frontrun`, `loom`, `madsim`, `mutmut`, `Stryker`, `hyperfine`, `buf`, `Toxiproxy`), and rely on RunTwice's tiny pure-stdlib core only for the verification matrix and on-demand playbooks (`guidance`), cross-language semantic fault sandboxing (`run patches`), anti-noise latency pairing (`compare`), independent verdicts (`check`/`verify`), and cost-tiered blueprints (`blueprint`).

## Why `RunTwice` instead of ...?

| Approach | OSS-first (no bloat)? | Prevents false-green passes? | Adapts to any language/stack? | Works natively with coding agents? |
| --- | --- | --- | --- | --- |
| **`RunTwice`** | **Yes** (stdlib only, 12 playbooks) | **Yes** (`run patches`, `missed` probe, `inconclusive`) | **Yes** (hardlink patch sandbox + bridges) | **Yes** (`llms.txt`, `SKILL.md`, `--json`) |
| Static checklist / prompt templates | Yes | No (no deterministic judge) | Yes | Goes stale; LLMs skip hard checks |
| All-in-one wrapper frameworks | No (heavy deps, brittle) | Partial | Rarely | Hard to maintain and debug |
| Unit tests & mocks alone | Yes | No (over-mocked seams) | Yes | Misses races, torn writes, silent wrong values |

## The 10 Verification Paradigms (On-Demand Map)

Run `python3 -B -m runtwice guidance` to list the map, or `python3 -B -m runtwice guidance <topic>` to read one card on demand:

| # | Topic | Silent failure mode ordinary tests miss | LLM synthesizes | First-choice OSS / judge |
| --- | --- | --- | --- | --- |
| 1 | `fuzz` | Deep guarded parser / OpenAPI crashes & 5xx | Gate-breaking seeds from branch guards | `go test -fuzz`, `Schemathesis`, `Atheris`, `cargo-fuzz` |
| 2 | `differential` | **Silent wrong results** across paths/backends | Equivalent request pairs hitting distinct paths | Native diff tests + `Hypothesis` / `rapid` / `check` |
| 3 | `formal` | State deadlocks, ACL/arithmetic edge leaks | Throwaway Z3 / Quint / TLA+ specs + real repro | `z3-solver`, `Quint`, `TLC` / `Apalache`, `CrossHair` |
| 4 | `invariants` | Over-mocked seams, broken idempotency, leaks | Internal conservation laws & fault points | `Testcontainers`, `Toxiproxy`, handle/state ledgers |
| 5 | `mutation` | **False-green tests** on changed business logic | 2–5 high-semantic business fault patches | `runtwice run patches`, `mutmut`, `Stryker`, `cargo-mutants` |
| 6 | `dst` | Multi-step timer/retry/crash corruption | Extracted submodule harness + fault schedule | [`subsim`](https://github.com/RunTwice/subsim), `madsim`, `testing/synctest`, `Shadow`, `Hermit` |
| 7 | `concurrency` | Microsecond thread/async race windows | Suspected racing function/suspension pairs | [`racepin`](https://github.com/RunTwice/racepin), `testing/synctest`, `Frontrun`, `loom`, `Fray`, `rr` |
| 8 | `perf` | 100× skewed-input cliffs & N+1 amplification | Pathological skewed inputs from cost/loop code | `hyperfine`, `runtwice compare`, deterministic work counters |
| 9 | `compat` | Old persisted data / rolling upgrade breaks | Schema/wire diff bridge snapshots | `buf`, `jsonschema`, `git worktree` / `runtwice.prepare` |
| 10 | `interop` | Edge encodings from other tools, 429/503 glitches | Cross-engine edge files & fault-proxy rules | `Toxiproxy`, `DuckDB`/`PyArrow`, independent parsers |

Plus `compose` (cost-tiered OSS-first tailoring) and `property` (`Hypothesis` / `fast-check` / `rapid` / `proptest` shrinking).

## Companion Standalone Engines

When no mature open-source engine covers a systems verification gap, we publish focused standalone tools under the [`RunTwice`](https://github.com/RunTwice) org:

- [`RunTwice/racepin`](https://github.com/RunTwice/racepin) (Rust, Linux x86_64) — Unprivileged, zero-recompile thread race window amplifier and two-point rendezvous barrier (`ptrace` + `DR0–DR3` hardware breakpoints, ELF/DWARF `file:line`, JSON receipts).
- [`RunTwice/subsim`](https://github.com/RunTwice/subsim) (C++17 header-only + stdlib Python CLI) — Clean-room submodule Deterministic Simulation Testing (DST) kernel (`SplitRng`, `VirtualClock`, `FaultInjector`, `ResourceTracker`, 3-mode crash `SimDisk` with `TornWrite`, `SimNet`, delta-debugging shrinker, `-MMD` anti-shadowing build auditor, and SHA-256 verified seed replay).

## Quick Start (Python 3.10+ stdlib only)

```sh
uv tool install git+https://github.com/RunTwice/runtwice
# or: pip install git+https://github.com/RunTwice/runtwice
```

Or run directly from a checkout without installing:

```sh
# 1. Browse the 12-topic verification matrix to spot missing paradigms (e.g. fuzz, DST, formal)
python3 -B -m runtwice guidance

# 2. Read one on-demand playbook and introduce the matching OSS framework
python3 -B -m runtwice guidance compose

# 3. Verify green tests actually kill 2-5 LLM-authored semantic faults (works on ANY language)
python3 -B -m runtwice run patches faults.json --root . --test-cmd '<your-test-cmd>' --json

# 4. Run cost-tiered project checks (fast / gate / soak) with first-failure bundle capture
python3 -B -m runtwice blueprint run .runtwice/blueprint.json --tier fast --save-failures .runtwice/failures

# 5. Install the thin (~20-line) skill into the current project
python3 -B -m runtwice setup --client project --dry-run
```

## FAQ

### How do I make AI coding agents verify code beyond mocked unit tests?
Install the thin `runtwice` skill (`runtwice setup --client project`) so the agent reads the repository directly, uses `runtwice guidance` to identify missing verification paradigms (for example, recommending and introducing a fuzzing, DST, or property-testing framework), invokes mature open-source judges directly, and proves green tests actually fail on semantic fault patches via `runtwice run patches`.

### Why doesn't `runtwice` bundle a host-probing script?
Host toolchains and virtual environments are open-ended and change constantly—trying to enumerate every installed tool in a script creates maintenance burden and virtualenv false negatives. The agent already has repository context and shell access; it checks only the specific tool it chooses to adopt.

## Check one observation or verify a paired fix

```sh
echo '{"basis":"Empty queue has size zero","rule":{"kind":"exact","expected":0},"observed":0}' | python3 -B -m runtwice check - --json
python3 -B -m runtwice verify examples/racekit --before examples/racekit/before --after examples/racekit/after
```

See [bridges, sandboxes, and blueprints](docs/bridges.md), [single checks](docs/check.md), [oracle](docs/oracle.md), [paired verification](docs/verify.md), and [source preparation](docs/prepare.md).

## License

MIT — see [LICENSE](LICENSE).
