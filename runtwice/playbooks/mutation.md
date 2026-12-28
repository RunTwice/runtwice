# 5. Targeted Semantic Fault Injection

**Trigger**
- Green unit or integration tests cover changed code, but it is unclear whether assertions catch realistic business or boundary mistakes.

**Minimal real experiment**
- Author 2–5 high-semantic faults from the real risk (flip a boundary, drop a guard, invert error handling, skip persistence) rather than noisy equivalent syntax edits.
- Run `runtwice patches faults.json --root . --test-cmd '<focused command>' --json`. For workspace monorepos, pass the monorepo root as `--root` and filter the package in `--test-cmd`.

**Independent oracle**
- Each fault should fail because the intended business assertion caught it. Inspect the failing test name and message rather than relying solely on exit status.

**False-green & false-positive pitfalls**
- A compile error, timeout, skipped test, zero-test run, or unrelated runner crash is not a valid kill.
- A survivor proves only that the selected test command missed that exact fault—check whether another test shard covers it before calling it a repo-wide gap.

**Ecosystem discovery**
- Use `runtwice patches` for fast cross-language semantic checks. If exhaustive automated mutation is justified, search GitHub or package registries for `mutation testing <lang>` and check incremental/CI cost.
