---
name: runtwice
description: Pair white-box LLM synthesis with deterministic open-source judges—beyond unit tests—to catch silent wrong results, false-green suites, races, cliffs, and upgrade breaks.
---

# RunTwice

Skip RunTwice for trivial edits—run the project's focused unit test or command directly.

When ordinary unit tests can stay green despite real risk, pair **white-box code reasoning** with **deterministic open-source tools** (prefer mature OSS over reinventing wrappers):
- **Check local runtimes & installed OSS tools**: `python3 -m runtwice doctor [PATH] --json`
- **Read one on-demand playbook**: `python3 -m runtwice guidance [compose|fuzz|differential|formal|invariants|mutation|dst|concurrency|perf|compat|interop|property]`
- **Handy zero-dependency sandboxes & judges**:
  - Cross-language semantic fault sandbox (test whether green tests kill 2-5 business faults you synthesize from the diff): `python3 -m runtwice run patches <file_or_-> --root . --test-cmd '<cmd>' --json`
  - Paired AB/BA latency & noise guard: `python3 -m runtwice compare --before '<cmd>' --after '<cmd>' --budget-pct 10 --json`
  - Independent oracle & paired fix proof: `python3 -m runtwice check - --json` · `python3 -m runtwice verify <exp> --before <old> --after <new> --json`
- **Tiered project blueprint (run any OSS CLI or native test under budgets + failure capture)**: `python3 -m runtwice blueprint run <file> --tier fast|gate|soak --save-failures .runtwice/failures --json`

Always keep expectations independent of the code under test, prove tests are not false-green, and report `inconclusive` honestly.
