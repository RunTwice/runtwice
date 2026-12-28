# Composition, S/M/L Scaling & OSS-First Protocol

**Core formula: White-box LLM synthesis x Deterministic open-source judge.**
Use the LLM to read real code and synthesize gate-breaking seeds, semantic faults, equivalent pairs, formal specs, and skewed inputs; rely on mature open-source tools and physical execution to render the verdict.

**Two Operating Modes (choose one—never mix ad-hoc)**
- **Mode A — Global Quality Assessment**: when asked how strong a repository's QA really is, map its real code and existing tests across the 16 topics (`Covered` / `Hollow` / `Missing` / `N/A`) with exact `file:line` risk evidence, then propose the top 1–3 highest-ROI structural upgrades.
- **Mode B — Targeted QA Execution**: when given a concrete QA goal, PR diff, or suspected bug, jump straight into **Discover → Reproduce → Verify**, land the minimal native check, and prove liveness with `runtwice patches` or `runtwice audit`.

**3-Stage Closed Loop: Discover → Reproduce → Verify**
Apply this loop across **correctness**, **performance**, **security**, and **usability/DX**:
1. **Discover**: inspect code/diffs against the 16-topic map (`runtwice map`) to spot missing paradigms.
2. **Reproduce**: collapse flaky or subjective findings into a minimal deterministic artifact (`racepin` receipt, shrunk `subsim` `failure_bundle.json`, Playwright `trace.zip`, or exact repro test).
3. **Verify**: confirm `before` fails and `after` passes, and prove tests are not hollow (`runtwice patches` with `compile_error` isolated, or `runtwice audit` verifying `sut_calls > 0`, `oracle_checks > 0`, and `total_faults > 0`).

**Step 1: Scale to project size (`S / M / L`)**

| Size | Typical repo | Default scope |
| --- | --- | --- |
| **`S`** (entry) | Small scripts, utility libs, tiny CLIs, zero-test repos | Minimal deps: `baseline` + 2–3 `runtwice patches` semantic faults (`<30s`). |
| **`M`** (core) | Web apps, browser IDEs, API services, AI gateways | Pick **1–2** missing mature OSS frameworks (Playwright, Schemathesis, Hypothesis, `go test -fuzz`, `testing/synctest`) and run them natively in CI (`fast` / `gate` / `soak`). |
| **`L`** (systems) | Distributed systems, storage engines, databases, C++/Rust kernels | Apply surgical single-module checks (`RunTwice/subsim`, `RunTwice/racepin`, `differential`/`formal`/`compat`) paired with `runtwice audit`. |

For pnpm/yarn/npm workspace monorepos, run `runtwice patches` from the monorepo root (`--root .`) with a package filter in `--test-cmd` so relative workspace symlinks resolve cleanly.

Skip RunTwice entirely for trivial edits (typos, copy, formatting)—run the existing focused check and stop.

**Step 2: 3-step framework recommendation protocol (OSS-first)**
1. **Cite concrete code evidence**: name the exact file/function and what current tests miss before proposing any tool.
2. **State minimal adoption footprint**: propose 1 mature OSS tool (or `racepin` / `subsim`), the 1–2 files touched, and expected runtime—confirm unless already authorized.
3. **Prove the first test is alive**: show it fails on a real or injected fault before passing—never leave a hollow green scaffold.
