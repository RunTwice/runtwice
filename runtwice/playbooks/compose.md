# Cost-Tiered Composition & OSS-First Workflow

**Core formula: White-box LLM synthesis x Deterministic open-source judge.**
Use the LLM's reading/reasoning strength to synthesize gate-breaking seeds, equivalent pairs, semantic faults, formal specs, and skewed inputs; rely on deterministic open-source tools and physical execution to render the verdict.

**Step 1: Skip trivial edits**
- Typo, copy, or trivial deterministic glue? Run the existing focused unit test or command and stop.

**Step 2: Read the real repo & compare against the verification matrix**
- Read the repository's source code, dependencies, and existing test suites directly to see what verification paradigms are already present and which high-leverage paradigms are missing (`fuzz`, `differential`, `formal`, `invariants`, `mutation`, `dst`, `concurrency`, `perf`, `compat`, `interop`, `property`).
- Pick the 1-3 paradigms that match real silent failure modes ordinary unit tests will miss.

**Step 3: Recommend and adopt mature open-source frameworks (do not reinvent)**
- When a repo lacks a framework that fits its risk profile (for example, a parser or OpenAPI service without fuzzing, a stateful protocol without DST/property tests, or concurrent native code without race amplification), proactively recommend and introduce a mature ecosystem tool from the matrix (e.g. `go test -fuzz`, `Schemathesis`, `Atheris`, `cargo-fuzz`, `Hypothesis`, `fast-check`, `rapid`, `proptest`, `z3-solver`, `Quint`, `testing/synctest`, `Frontrun`, `loom`, `madsim`, `mutmut`, `Stryker`, `cargo-mutants`, `hyperfine`, `buf`, `Toxiproxy`, or standalone engines `RunTwice/racepin` / `RunTwice/subsim`).
- Check local availability with a quick shell command only for the specific tool you plan to use—no giant host-probing scripts.
- Before adding an OSS tool to a repo's blueprint, trial it on a real good/bad pair: confirm non-interactive exit codes, reproducible seed/counterexample export, and acceptable runtime. Record rejected tools in `rejected_tools` so future sessions do not retry them.

**Step 4: Tier by cost & preserve first failures**
- Persist the tailored checks in `blueprint.json` with tiers:
  - `fast` (<30s): edit-time semantic fault check / focused tests
  - `gate` (1-3m): PR differential, short fuzz, hermetic seam & perf budget
  - `soak` (long): background fuzz/DST/recovery jobs
- Run via `python3 -m runtwice blueprint run <file> --tier fast --save-failures .runtwice/failures --json`.
