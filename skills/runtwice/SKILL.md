---
name: runtwice
description: Guide coding agents from S/M/L repositories to the right OSS testing tools and prove green tests actually catch real bugs (anti-false-green).
---

# RunTwice

Skip RunTwice for trivial edits—run the project's focused test directly.

Use the 3 flat commands (**Discover → Reproduce → Verify**):
1. **Map missing verification paradigms** (16 topics, `entry` → `core` → `systems`, S/M/L scaling):
   `runtwice map [topic]`
   Before adding any OSS framework: cite concrete file/function risk evidence, state minimal footprint (1 tool, 1–2 files), and prove the first test fails on a real/injected fault before passing.
2. **Prove tests catch real semantic faults** (any language; `.git`-excluded hardlink sandbox; `compile_error` never falsely counted as `killed`):
   `runtwice patches <faults.json_or_-> --root . [--build-cmd '<cmd>'] --test-cmd '<cmd>' --json`
3. **Audit DST/test receipts against false greens** (compatible with `RunTwice/subsim`, Go `testing/synctest`, Rust `turmoil`/`madsim`, Java `OpenDST`/`Tickloom`, Python `detloop`, TS `Chronos`):
   - Offline: `runtwice audit <receipt.json_or_-> --min-seeds 100 --require-faults --json`
   - Run + determinism check: `runtwice audit --run '<cmd>' --sut <path> --driver <path> --require-faults --determinism-check --bundle-out failure.json --json`
   - SHA-256 replay (catches cheating fixes): `runtwice audit --replay failure.json --json`

Exit codes: `0` pass/reproduced/fixed · `1` fail/nondeterministic · `2` false_green_rejected/inconclusive/invalid.
