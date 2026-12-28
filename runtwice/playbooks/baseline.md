# 0. Minimal Credible Baseline

**Trigger**
- Small scripts, utility libraries, tiny CLIs, or legacy modules with zero tests or only mock-heavy smoke checks.

**Minimal real experiment**
- Read the entrypoint and 1–2 highest-risk functions, then run 2–5 behavior-first tests against real inputs (temp files, loopback HTTP, or embedded storage) using the language native runner.
- If the assertions may miss a specific mistake, try that one change with `runtwice patches`. Skip the extra runs if a direct before/after comparison already answers the question.

**Independent oracle**
- Assert observable outputs, exit codes, persisted state, and error contracts derived from requirements—avoid mocking the function internals.

**False-green & false-positive pitfalls**
- A green scaffold with zero assertions, skipped tests, or mocked internal seams gives false confidence.
- Do not introduce heavy fuzzing, browser, or simulation infrastructure before a real defect class demands it.

**Ecosystem discovery**
- Check existing repo manifests and CI first. Otherwise use the language standard/built-in test runner; search package registries only if real fixture or isolation gaps remain.
