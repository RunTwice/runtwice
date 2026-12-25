# 0. Minimal Credible Baseline (Small & Zero-Test Repos)

**Target blind spot**
- Small scripts, utility libraries, tiny CLIs, or legacy repositories with zero tests—or only brittle, mock-heavy smoke checks that stay green even when core behavior breaks.

**LLM white-box synthesis**
- Read the entrypoint and 1–2 highest-risk functions directly. Write 2–5 behavior-first tests exercising real boundaries (real inputs, temp files, real SQLite/HTTP loopback if applicable) instead of mocking the function's own internals.
- Do NOT introduce heavy frameworks (fuzzers, formal solvers, E2E browsers, DST harnesses) for an `S`-sized repo unless a concrete bug class demands it.

**First-choice open-source engines**
- Python: stdlib `unittest` or `pytest`
- JavaScript / TypeScript: `node --test` or `vitest`
- Go: stdlib `go test`
- Rust: built-in `cargo test`
- C / C++: `ctest` / `doctest` / minimal standalone assertion binary

**Deterministic judge & anti-false-green**
- Immediately verify the new baseline is not hollow by synthesizing 2–3 targeted semantic fault patches (e.g., flip a boundary condition, drop a guard, swap a fallback) and running:
  `python3 -m runtwice run patches faults.json --root . --test-cmd '<test-cmd>' --json`
- Every semantic fault must be killed (`fail` under the patch) while the unmodified baseline passes cleanly.
