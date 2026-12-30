# Changelog

All notable changes to `runtwice` are documented in this file.

## [0.5.0] - 2026-12-30

### What changed

- **Behavior-based method discovery & 8 shortcut aliases.** `runtwice map` now starts from observed system behavior cues instead of problem labels and adds 8 shortcut aliases (`stateful`, `metamorphic`, `semantic`, `combinatorial`, `recovery`, `temporal`, `consistency`, `history`) derived dynamically from `TOPIC_ALIASES` while keeping all 16 canonical cards unchanged.
- **One-hop `SKILL.md` routing & high-yield blind-spot checklists.** Slimmed `SKILL.md` (2,630 bytes, byte-identical across `runtwice/` and `skills/runtwice/`) to jump straight to one targeted `runtwice map <topic>` command, restored the `2×2` verification matrix in `compose.md`, unified `candidate` / `confirmed` / `no_violation_observed` / `blocked` / `inconclusive` statuses, scoped `dst.md` assertions to each module's real contract, and added compact blind-spot checklists to `property.md`, `invariants.md`, and `differential.md`.
- **Benchmarks & incubating QA skill.** Added the offline synthetic `benchmarks/target_selection/` fixture, published the 27-slot Go/JS/Python [one-hop method discovery pilot](benchmarks/method-discovery-pilot.md) (9/9 direct card loads, 4.7% fewer total tokens than the native baseline, tied 7/9 target recall), and added the standalone incubating `experimental/user-journey-testing/` skill (excluded from wheels and source package discovery).

### Upgrade notes

- **No breaking CLI or JSON schema changes.** All three flat commands (`map`, `patches`, `audit`) and the 16 canonical `runtwice map --json` topics stay compatible. Refresh `.agents/skills/runtwice/SKILL.md` to adopt the one-hop routing layout. See the [migration guide](docs/migration-0.5.md).

## [0.4.0] - 2026-12-29

### What changed

- Install the updated project skill and start with a testing problem in `runtwice map`. Choose a focused check, account for planning time and keep required CI in place.
- [New field guides](https://runtwice.github.io/runtwice/#examples) cover test prioritization, pricing rules, SQLite retries, pagination and verifying a fix. Compare two serial groups with the [calculator](https://runtwice.github.io/runtwice/test-prioritization/#calculator).
- `patches` copies source and test files using reflinks where supported or real copies elsewhere. Dependency directories still use symlinks. Workspace diagnostics and failure reporting are more precise.
- Verify actual execution with structured reports, `--require-execution`, `--min-executed` and `--require-test`. Use `--cargo-cache run` for a per-run Rust build cache. Explicit timeouts are respected.

### Upgrade notes

- **Breaking for map JSON consumers.** `discovery_cues` replaces `recommended_tools`. Treat entries as search terms. All three top-level commands remain available. See the [migration guide](docs/migration-0.4.md).
- The [pilot](benchmarks/prioritization.md) found that a separate ranking call cost more time than it saved in all three local cases. There is no automatic CI scheduler.

## [0.3.0] - 2026-12-27

### Verification changes

- Require a test failure for every mutation before returning `pass`. Preserve `fail` for survivors. Incomplete batches without a survivor now return `inconclusive` (exit 2). Inspect `untested_ids` and `unattributed`.
- Apply all receipt checks to both runs before comparing trace samples. Expose `second_audit` and `failed_run`. Reject incompatible mode flags and invalid time limits.
- See the [migration guide](docs/migration-0.3.md) for changes that can affect automation.

### Added

- `runtwice patches --demo`, patch-list validation with `--check`, updated skill and [PR evidence template](docs/agent-review.md).
- [Ten offline cases](benchmarks/README.md), optional agent comparison and installation checks for both wheels and source archives.

## [0.2.1] - 2026-12-26
### Improved
- Added **Two Operating Modes** (Global Quality Scorecard vs. Targeted Execution) to `SKILL.md` and `playbooks/compose.md` so coding agents both assess repository-wide quality and land concrete QA checks quickly without ad-hoc spot-poking.
- Clarified `{receipt}` and `RUNTWICE_DST_RECEIPT` in `runtwice audit --help` for `--run`.
- Added `--min-seeds 100` to the `audit --run` example in `SKILL.md` and reminded agents to check existing repo mutation/fuzz scripts before adding redundant ones.
- Read expected package version dynamically from `pyproject.toml` in CI `dist-smoke`.

## [0.2.0] - 2026-12-26
### Breaking Changes (Architectural Slimming)
- Converged the CLI from 9 top-level / 16 nested commands (18 modules, 3,985 LOC) to **3 flat commands** (`map`, `patches`, `audit`; 6 modules, 1,525 LOC).
- Removed historical `0.1.x` modules (`blueprint`, `bridges`, `compare`, `check`, `verify`, `prepare`, `extract`, `oracle`, `order`, `schedule`, `identity`, `provenance`, `gotest`) and Python-only AST `mutate` path. All prior code, examples, and round2/round3 reports remain preserved on git tag `v0.1.9`.
- See [`docs/migration-0.2.md`](docs/migration-0.2.md) for the exact command mapping table.

### Added
- Replaced 8 historical research examples with 2 self-contained teaching examples: `examples/01-catch-a-real-bug/` and `examples/02-reject-a-false-green/`.
- Unified docs into `docs/patches.md`, `docs/audit.md`, and `docs/migration-0.2.md`.
- Consolidated `SKILL.md` installation under `runtwice map --install-skill`.

## [0.1.9] - 2026-12-26
### Added
- Cross-language AI anti-false-green DST gate: `runtwice dst {audit, run, replay}` (`runtwice/dst.py` + `docs/dst.md` + `tests/test_dst.py`), 100% compatible with `RunTwice/subsim`'s `receipt.json` and usable with Go (`testing/synctest`), Rust (`turmoil`/`madsim`), Java (`OpenDST`/`Tickloom`/`Fray`), Python (`detloop`), and TypeScript (`Chronos`/`Determined`).
- Enforces stale-receipt removal before execution, `executed_seeds`/`sut_calls`/`oracle_checks`/`total_faults`/`fault_sites` checks, strict JSON parsing (no duplicate keys, no `NaN`/`Infinity`, no booleans masquerading as ints), `--determinism-check` dual-run trace-hash verification, SHA-256 input sealing, and replay anti-cheating checks (`FALSE_GREEN_REJECTED` when an edit passes without valid SUT/oracle execution).
- Updated `playbooks/dst.md` and `guidance.py` (`dst` topic `status: "native"`) with all 6 language ecosystems and process-level simulators.

## [0.1.8] - 2026-12-26
### Added
- Self-dogfooding regression suite (`tests/test_dogfood.py`) proving `runtwice run patches` kills real semantic faults in `runtwice/oracle.py`, rejects weak no-op tests as `survived`, and isolates syntax errors as `compile_error`.
- `docs/README.md` separating active architecture/command guides from historical evaluation reports.
- Explicit `Limitations` section in `README.md`, focused `[tool.ruff.lint]` config in `pyproject.toml`, `.github/release.yml`, and grouped monthly Dependabot config.
- Zero-warning CI upgrades: SHA-pinned Actions v7, `cache: false` on `setup-go` (fixes missing `go.sum` annotation), `ruff check`, live dogfooding CLI step, installed wheel/sdist smoke test outside the git checkout, and `ci-gate`.

### Fixed
- Removed unused local variable `it` in `tests/test_compare.py` flagged by `ruff`.

## [0.1.7] - 2026-12-26
### Fixed
- `run patches` now automatically appends `-buildvcs=false` to `GOFLAGS` inside its `.git`-excluded hardlink sandbox so Go `go build ./...` works out of the box without VCS stamping failures.
- `_classify_failure` preserves preceding root-cause lines for trailing build hints (`[build failed]`, `Use -buildvcs=false`) and appends assertion context right next to `--- FAIL:` lines.

### Added
- `--version` / `-V` flag and `runtwice version [--json]` subcommand (`__version__`).
- Explicit fallback/install-on-demand guidance in `playbooks/security.md` when `semgrep`/`gitleaks`/`trivy`/`Schemathesis`/`z3` are absent locally.

## [0.1.6] - 2026-12-26
### Added
- Added `security` (`12. Security, AuthZ Boundaries & Abuse Resistance`) and `usability` (`13. Usability, DX Blind-Trial & Operability`) playbooks to round out correctness, performance, security, and usability/DX coverage (16 topics total).
- Added the explicit **Discover → Reproduce → Verify** 3-stage closed loop to `playbooks/compose.md`.

## [0.1.5] - 2026-12-26
### Fixed
- `run patches` now distinguishes compile/build/syntax errors (`compile_error`) from real test failures instead of falsely counting non-compiling patches as `killed` (anti-false-kill).
- Returns `verdict: "inconclusive"` (exit `2`) when compile errors occur without survivors.

### Added
- Optional `--build-cmd` flag on `run patches` for clean compile-error separation.
- Inline JSON input schema (`find`/`replace`) in `run patches --help`.
- Concrete failing test-name extraction (Go, pytest, unittest, Rust, JS) in `detail` output.

## [0.1.4] - 2026-12-25
### Added
- Added `baseline` (`0. Minimal Credible Baseline`) and `e2e` (`11. Full-Stack & Browser E2E Closed-Loop`) playbooks to cover small zero-test repos and full-stack Web apps/IDEs.
- Added `tier` (`entry` | `core` | `systems`) to the 14-topic verification matrix in `guidance.py` and CLI output.
- Added S/M/L project-size scaling rules and a 3-step evidence-first OSS framework recommendation protocol to `playbooks/compose.md`, plus a 30-second starting guide table to `README.md`.

## [0.1.3] - 2026-12-25
### Removed
- Removed the `doctor` command and `runtwice/doctor.py` hardcoded host-probing table to avoid unmaintainable tool enumeration and virtualenv false negatives.

### Changed
- Kept `guidance` as a pure static 12-topic verification matrix with `recommended_tools` so agents can inspect repository context directly, spot missing paradigms (e.g., fuzzing, DST, formal, concurrency), and proactively recommend/introduce mature open-source frameworks.

## [0.1.2] - 2026-12-25
### Added
- `llms.txt` agent spec, dark/light SVG logos (`assets/logo-{dark,light}.svg`), and `assets/architecture.svg`.
- Comparison table (`Why RunTwice instead of ...?`), FAQ headings, badges, and `.github/dependabot.yml`.

## [0.1.1] - 2026-12-25
### Added
- Probed standalone companion engines `RunTwice/racepin` (`concurrency`) and `RunTwice/subsim` (`dst`) in `doctor.py` and `guidance.py`.
- Linked both repositories in `playbooks/concurrency.md`, `playbooks/dst.md`, and `README.md`.

## [0.1.0] - 2026-12-25
### Added
- Initial public release: pure Python 3.10+ stdlib verification toolkit with `doctor`, 12 on-demand playbooks (`guidance`), cross-language semantic fault sandbox (`run patches`), Python AST mutator (`run mutate`), AB/BA paired comparator (`compare`), `check`/`verify`, `blueprint`, and `setup`.
