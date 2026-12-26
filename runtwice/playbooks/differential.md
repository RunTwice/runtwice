# 2. Metamorphic & Equivalent-Path Differential Oracle

**Target blind spot**
- **Silent wrong results** (no crash, no error log): an optimized/indexed/cached path returns a different answer or error classification than a plain reference or fallback path.

**LLM white-box synthesis**
- Read new feature or optimizer/cache code to spot hidden edge conditions (nulls, NaNs, zero values, tie-breaking, duplicate keys, predicate reordering).
- Construct pairs of **semantically equivalent requests** routed through distinct code paths (e.g., indexed vs full scan, cached vs uncached, `memory` vs persistent backend, reordered boolean clauses).

**First-choice open-source engines**
- Project-native differential test harnesses (`go test`, `pytest`, `vitest`) paired with `Hypothesis` / `fast-check` / `rapid` to generate & shrink divergent inputs.
- Use strict type-sensitive equality assertions in the project's native test suite (distinguish booleans, ints, floats, and duplicates).

**Deterministic judge & anti-false-green**
- Compare both **observable results** and **error/conflict classifications** (e.g. `409` vs `500`).
- Never share mutable cache state between the two compared paths, and never silently pass if one backend was skipped (`inconclusive`).
