---
name: runtwice
description: Guide coding agents across global repo quality assessments and targeted QA verification, using mature OSS tools and anti-false-green checks.
---

# RunTwice

Skip RunTwice for trivial edits—run the project's focused test directly. Always check existing repo mutation/fuzz scripts before adding redundant ones.

Pick the mode that matches the task:
- **Mode A — Global Quality Assessment**: first trace CI triggers, test discovery, failure propagation, and required gates, then probe the 1–2 highest-risk assumptions against `runtwice map` (`entry` → `core` → `systems`); output a **Quality Scorecard** (`Covered` / `Hollow` / `Missing` / `N/A`) backed by exact `file:line` risk evidence and propose the top 1–3 structural upgrades (cite minimal footprint before installing any OSS tool).
- **Mode B — Targeted QA Execution**: go straight to **Discover → Reproduce → Verify**, land the minimal native test/reproducer, and prove liveness via `patches` or `audit` when test strength is in question; separate target-contract violations, incidental findings, and test gaps, and block only on demonstrated impact against the requested contract.

Use the 3 flat commands:
1. **Map missing verification paradigms** (16 topics, `entry` → `core` → `systems`, S/M/L scaling):
   `runtwice map [topic]`
2. **Prove tests catch real semantic faults** (any language; hardlink sandbox preserving `node_modules`/`.venv`; `compile_error` never falsely counted as `killed`):
   `runtwice patches <faults.json_or_-> --root . [--build-cmd '<cmd>'] --test-cmd '<cmd>' --json`
   - Patch JSON: `[{"id":"...","file":"path/to/file","find":"exact unique snippet","replace":"mutated snippet"}]` (example: `--timeout 60` for compiled/multi-package tests).
3. **Audit DST/test receipts against false greens** (compatible with `RunTwice/subsim`, Go `testing/synctest`, Rust `turmoil`/`madsim`, Java `OpenDST`/`Tickloom`, Python `detloop`, TS `Chronos`):
   - Offline: `runtwice audit <receipt.json_or_-> --min-seeds 100 --require-faults --json`
   - Run + determinism check: `runtwice audit --run '<cmd>' --sut <path> --driver <path> --min-seeds 100 --require-faults --determinism-check --bundle-out failure.json --json`
   - SHA-256 replay (catches cheating fixes): `runtwice audit --replay failure.json --json`

Exit codes: `0` pass/reproduced/fixed · `1` fail/nondeterministic · `2` false_green_rejected/inconclusive/invalid.
