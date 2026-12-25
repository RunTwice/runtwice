# Cost-Tiered Composition & OSS-First Workflow

**Core formula: White-box LLM synthesis x Deterministic open-source judge.**
Use the LLM's reading/reasoning strength to synthesize gate-breaking seeds, equivalent pairs, semantic faults, formal specs, and skewed inputs; rely on deterministic open-source tools and physical execution to render the verdict.

**3-Stage Closed Loop: Discover → Reproduce → Verify**
Apply this loop across all four quality dimensions—**correctness**, **performance**, **security**, and **usability/DX**:
1. **Discover**: read real code/diffs against the 16-topic matrix (or run a zero-context blind-agent trial for DX/usability and white-box cost/auth scans for perf/security).
2. **Reproduce**: collapse flaky or subjective findings into a minimal deterministic artifact (`racepin` receipt, shrunk `subsim` `failure_bundle.json`, `runtwice compare` AB/BA receipt, Playwright `trace.zip`, or exact blind-trial stderr).
3. **Verify**: confirm the fix passes `before`-fails / `after`-passes pairing, keeps controls/latency within budget, and passes anti-false-green liveness (`run patches` with `compile_error` isolated, `verdict: "triggered"`, or `total_faults > 0`), then promote the reproducer into the repo's test suite.

**Step 1: Scale to project size (`S / M / L`)**

| Size | Typical repo | Default scope |
| --- | --- | --- |
| **`S`** (entry) | Small scripts, utility libraries, tiny CLIs, zero-test repos | Keep zero/minimal new deps. Use `baseline` + 2–3 `runtwice run patches` semantic faults. Finish in `<30s`. |
| **`M`** (core) | Web apps, browser IDEs, API services, AI gateways | Read the repo against the 16-topic matrix, introduce **1–2** missing mature OSS frameworks (e.g., Playwright, Schemathesis, Hypothesis, `go test -fuzz`, `testing/synctest`), and tier checks into `fast`/`gate`/`soak`. |
| **`L`** (systems) | Large distributed systems, storage engines, databases, C++/Rust kernels | Never try to wrap the whole repo. Apply surgical verification on the changed risk surface (single-module `RunTwice/subsim`, targeted `RunTwice/racepin`, local `differential`/`formal`/`compat`) and hook `soak` into existing heavy CI/cluster runners. |

Skip RunTwice entirely for trivial edits (typos, copy, pure formatting)—run the existing focused check and stop.

**Step 2: Read the real repo & compare against the 16-topic verification matrix**
- Read the repository's source code, dependencies, and existing test suites directly to see what paradigms are already present and which high-leverage paradigms are missing (`baseline`, `mutation`, `property`, `e2e`, `usability`, `fuzz`, `differential`, `invariants`, `security`, `perf`, `compat`, `interop`, `formal`, `concurrency`, `dst`).
- Pick the 1–3 paradigms that match real silent failure modes ordinary unit tests will miss.

**Step 3: 3-step framework recommendation protocol (OSS-first)**
1. **Cite concrete code evidence**: name the exact file/function and explain what current tests miss before proposing any new framework.
2. **State minimal adoption footprint**: propose 1 mature OSS tool (or `RunTwice/racepin` / `RunTwice/subsim`), the 1–2 files touched, and expected runtime—confirm with the user unless already authorized. Check local availability with a quick shell command only for that specific tool.
3. **Prove the first test is alive**: trial the tool on a real or injected fault so it demonstrably fails on the bug and passes on the fix—never leave a hollow green scaffold. Record rejected tools in `rejected_tools`.

**Step 4: Tier by cost & preserve first failures**
- Persist tailored checks in `blueprint.json` with tiers:
  - `fast` (<30s): edit-time semantic fault check / focused tests
  - `gate` (1–3m): PR differential, short fuzz, E2E smoke, hermetic seam & perf budget
  - `soak` (long): background fuzz/DST/recovery/cluster jobs
- Run via `python3 -m runtwice blueprint run <file> --tier fast --save-failures .runtwice/failures --json`.
