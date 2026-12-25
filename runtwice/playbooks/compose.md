# Cost-Tiered Composition & OSS-First Workflow

**Core formula: White-box LLM synthesis x Deterministic open-source judge.**
Use the LLM's reading/reasoning strength to synthesize gate-breaking seeds, equivalent pairs, semantic faults, formal specs, and skewed inputs; rely on deterministic open-source tools and physical execution to render the verdict.

**Step 1: Skip trivial edits**
- Typo, copy, or trivial deterministic glue? Run the existing focused unit test or command and stop.

**Step 2: Read the real repo & pick 1-3 high-leverage paradigms**
- Inspect local runtimes/venvs (`python3 -m runtwice doctor <repo> --json`), then use your own code understanding—never a static rule list—to decide which silent failure modes ordinary unit tests will miss (`fuzz`, `differential`, `formal`, `invariants`, `mutation`, `dst`, `concurrency`, `perf`, `compat`, `interop`, `property`).

**Step 3: Prefer mature open-source tools (do not reinvent)**
- Search and adopt existing ecosystem OSS directly (e.g. `z3-solver`, `Quint`, `Schemathesis`, `Hypothesis`, `fast-check`, `rapid`, `proptest`, `go test -fuzz`, `testing/synctest`, `Frontrun`, `loom`, `madsim`, `mutmut`, `Stryker`, `cargo-mutants`, `hyperfine`, `buf`, `Toxiproxy`).
- Before adding an OSS tool to a repo's blueprint, trial it on a real good/bad pair: confirm non-interactive exit codes, reproducible seed/counterexample export, and acceptable runtime. Record rejected tools in `rejected_tools` so future sessions do not retry them.

**Step 4: Tier by cost & preserve first failures**
- Persist the tailored checks in `blueprint.json` with tiers:
  - `fast` (<30s): edit-time semantic fault check / focused tests
  - `gate` (1-3m): PR differential, short fuzz, hermetic seam & perf budget
  - `soak` (long): background fuzz/DST/recovery jobs
- Run via `python3 -m runtwice blueprint run <file> --tier fast --save-failures .runtwice/failures --json`.
