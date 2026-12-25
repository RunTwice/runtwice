# 5. Incremental High-Semantic Diff Mutation

**Target blind spot**
- Existing unit tests are 100% green, yet key changed business logic is not actually protected by meaningful assertions ("rubber-stamp tests").

**LLM white-box synthesis**
- Read `git diff` and skip noisy equivalent syntactic edits; instead author **2-5 high-semantic business fault patches** (e.g., skipping an auth/amount check, dropping an edge guard, inverting retry/conflict classification, breaking a default privilege).

**First-choice open-source engines & RunTwice sandbox**
- Cross-language semantic patch sandbox (works on Go, Python, Rust, TS, C++, SQL; zero external deps; never mutates working tree):
  `python3 -m runtwice run patches <patches.json_or_dash> --root . --test-cmd '<cmd>' --json`
- Exhaustive language-specific OSS mutators: `mutmut` (Python), `Stryker` (TS/JS), `cargo-mutants` (Rust), `gremlins` (Go), or built-in `runtwice run mutate` (Python AST).

**Deterministic judge & anti-false-green**
- Baseline `--test-cmd` must pass first (`invalid` otherwise).
- Any non-equivalent semantic fault that still exits 0 exposes a real missing test assertion; write a contract test and re-run to confirm it is killed.
