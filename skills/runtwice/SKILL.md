---
name: runtwice
description: Scale Discover-Reproduce-Verify across correctness, performance, security, and usability—from small scripts and full-stack web apps to distributed systems kernels—using mature OSS judges and anti-false-green receipts.
---

# RunTwice

Skip RunTwice for trivial edits—run the project's focused unit test or command directly.

Read the repository directly, run **Discover → Reproduce → Verify**, scale effort to project size (**S**: `baseline` + 2–3 `run patches`, <30s · **M**: adopt 1–2 missing OSS frameworks + tiered `blueprint` · **L**: surgical submodule checks via `subsim`/`racepin`/differential/formal), and use:
- **16-topic verification matrix & on-demand playbooks** (`entry`: `compose`, `baseline`, `mutation`, `property`, `e2e`, `usability` · `core`: `fuzz`, `differential`, `invariants`, `security`, `perf`, `compat`, `interop` · `systems`: `formal`, `concurrency`, `dst`):
  `python3 -m runtwice guidance [topic]`
- **Adopt missing OSS frameworks cleanly**: (1) cite exact file/function risk evidence, (2) state minimal footprint (1 tool, 1–2 files) and confirm, (3) prove the first test fails on a real/injected fault before passing.
- **Zero-dependency sandboxes & judges**:
  - Cross-language semantic fault sandbox (`compile_error` isolated to prevent false kills): `python3 -m runtwice run patches <file_or_-> --root . [--build-cmd '<cmd>'] --test-cmd '<cmd>' --json`
  - Paired AB/BA latency guard: `python3 -m runtwice compare --before '<cmd>' --after '<cmd>' --budget-pct 10 --json`
  - Independent oracle & paired fix proof: `python3 -m runtwice check - --json` · `python3 -m runtwice verify <exp> --before <old> --after <new> --json`
  - Cost-tiered blueprint runner: `python3 -m runtwice blueprint run <file> --tier fast|gate|soak --save-failures .runtwice/failures --json`

Always keep expectations independent, prove tests are not false-green, and report `inconclusive` honestly.
