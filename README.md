<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
    <img alt="RunTwice" src="assets/logo-light.svg" width="260">
  </picture>
</p>

<p align="center">
  <strong>Help coding agents choose the right tests—and prove they catch bugs.</strong><br>
  Three flat commands. Zero runtime dependencies (Python 3.10+ stdlib only).
</p>

<p align="center">
  <a href="https://github.com/RunTwice/runtwice/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/RunTwice/runtwice/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://github.com/RunTwice/runtwice/releases"><img alt="Release" src="https://img.shields.io/github/v/release/RunTwice/runtwice"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-blue.svg"></a>
  <img alt="Python 3.10+ stdlib" src="https://img.shields.io/badge/Python-3.10%2B%20stdlib-0284c7">
</p>

> Using a coding agent? Point it at [`llms.txt`](llms.txt) or install [`skills/runtwice/SKILL.md`](skills/runtwice/SKILL.md) with `runtwice map --install-skill`.

## Three Commands

| Command | What it does |
| --- | --- |
| **`runtwice map`** | Browse the 16-topic verification map (`entry` → `core` → `systems`) and pick mature OSS tools |
| **`runtwice patches`** | Inject semantic bug patches in a hardlink sandbox (any language) to prove green tests aren't hollow |
| **`runtwice audit`** | Reject false-green DST/test receipts (`sut_calls == 0`, `oracle_checks == 0`, unhit faults) across C++, Rust, Go, Java, Python, and TS—with optional `--run` determinism checks and `--replay` anti-cheating verification |

Exit codes: `0` pass / reproduced / fixed · `1` fail / nondeterministic · `2` `false_green_rejected` / `inconclusive` / `invalid`.

## Quick Start

```sh
uv tool install git+https://github.com/RunTwice/runtwice
# or: pip install git+https://github.com/RunTwice/runtwice

# 1. Discover which verification paradigm your repo is missing (and load one playbook)
runtwice map
runtwice map dst

# 2. Prove green tests actually catch a real bug (works on Go, Python, Rust, TS, C++)
runtwice patches faults.json --root . --test-cmd 'pytest -q' --json

# 3. Reject a false-green DST receipt from any language (or RunTwice/subsim)
runtwice audit receipt.json --min-seeds 100 --require-faults --json
```

Try the two self-contained examples:
- [`examples/01-catch-a-real-bug/`](examples/01-catch-a-real-bug/) — weak test lets an off-by-one bug survive (`exit 1`); boundary test kills it (`exit 0`).
- [`examples/02-reject-a-false-green/`](examples/02-reject-a-false-green/) — seemingly green receipt with `oracle_checks=0` is rejected (`exit 2`).

## The 16-Topic Verification Map

| Tier | Topic | Blind spot ordinary tests miss | Recommended OSS / built-in |
| --- | --- | --- | --- |
| `entry` | `compose` | Wrong effort level / tool choice | `runtwice map`, `runtwice patches`, `runtwice audit` |
| `entry` | `baseline` | Zero tests or mock-only smoke checks | `pytest`, `vitest`, `go test`, `cargo test`, `runtwice patches` |
| `entry` | `mutation` | False-green tests on changed logic | `runtwice patches`, `mutmut`, `Stryker`, `cargo-mutants`, `gremlins` |
| `entry` | `property` | Edge cases in codecs, math, stateful APIs | `Hypothesis`, `fast-check`, `rapid`, `proptest` |
| `entry` | `e2e` | UI/backend drift, hung retries, 5xx | `Playwright`, `Cypress`, `runtwice patches` |
| `entry` | `usability` | Confusing `--help`, cryptic errors, a11y gaps | blind-agent DX trial, `Playwright`, `axe-core` |
| `core` | `fuzz` | Deep guarded parser / OpenAPI crashes | `go test -fuzz`, `Schemathesis`, `Atheris`, `cargo-fuzz`, `libFuzzer` |
| `core` | `differential` | Silent wrong results across dual paths | `Hypothesis`, `rapid`, `fast-check`, `proptest` |
| `core` | `invariants` | Over-mocked seams, idempotency, leaks | `Testcontainers`, `Toxiproxy`, state ledgers |
| `core` | `security` | IDOR, auth bypass, injection, secrets | `semgrep`, `gitleaks`, `trivy`, `Schemathesis`, `z3-solver` |
| `core` | `perf` | Skewed-input cliffs, N+1 amplification | `hyperfine`, `pytest-benchmark`, `go test -bench`, `criterion` |
| `core` | `compat` | Old persisted data / upgrade breaks | `buf`, `jsonschema`, `git worktree` |
| `core` | `interop` | Edge encodings, 429/503 upstream glitches | `Toxiproxy`, `DuckDB`, `PyArrow`, independent parsers |
| `systems` | `formal` | Deadlocks, ACL / arithmetic edge leaks | `z3-solver`, `Quint`, `TLC / Apalache`, `CrossHair`, `Kani` |
| `systems` | `concurrency` | Microsecond thread/async race windows | [`RunTwice/racepin`](https://github.com/RunTwice/racepin), `testing/synctest`, `Frontrun`, `loom`, `Fray`, `rr` |
| `systems` | `dst` | Multi-step timer/retry/crash corruption | `runtwice audit`, [`RunTwice/subsim`](https://github.com/RunTwice/subsim), `turmoil`/`madsim`, `testing/synctest`, `OpenDST`/`Tickloom`, `detloop`, `Chronos`, `Shadow` |

## Companion Engines

- [`RunTwice/racepin`](https://github.com/RunTwice/racepin) — Unprivileged, zero-recompile Linux x86_64 race amplifier (`ptrace` + `DR0–DR3`).
- [`RunTwice/subsim`](https://github.com/RunTwice/subsim) — Clean-room C++17 header-only submodule DST kernel + `-MMD` anti-shadowing auditor.

## Limitations

- **Fault injection is not exhaustive proof**: `runtwice patches` proves your tests catch the injected semantic faults—not every possible bug.
- **External judges keep their own runtimes**: `runtwice` never wraps third-party fuzzers or benchmarks; agents call native tools directly.
- **Receipt integrity vs. truth**: `runtwice audit` verifies receipt consistency, non-zero execution/oracle/fault counters, dual-run determinism, and SHA-256 input drift—it trusts the runner to accurately report counters unless paired with `subsim` or native instrumentation.

See [`docs/`](docs/README.md) ([`patches.md`](docs/patches.md), [`audit.md`](docs/audit.md), [`migration-0.2.md`](docs/migration-0.2.md)). Historical `0.1.x` commands and research benchmarks remain on git tag [`v0.1.9`](https://github.com/RunTwice/runtwice/releases/tag/v0.1.9).

## License

MIT — see [LICENSE](LICENSE).
