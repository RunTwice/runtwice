---
name: runtwice
description: Guide coding agents across budgeted repo quality checks and targeted QA verification, preferring native OSS tools with explicit timeouts and anti-false-green semantic fault checks.
---

# RunTwice

**Version note.** This skill tracks `main`. The [v0.2.1 skill](https://github.com/RunTwice/runtwice/blob/v0.2.1/skills/runtwice/SKILL.md) matches the release without `patches --check`. Check flag availability with `runtwice patches --help`. The separate `map --check` checks the installed skill.

Skip RunTwice for trivial edits—run the project's focused test directly. Always check existing repo mutation/fuzz scripts and prefer native language tools (with explicit timeouts) before adding redundant ones.

Pick the mode that matches the task:
- **Mode A — Budgeted Global Quality Assessment**: first trace CI triggers, test discovery, failure propagation, and required gates. Then probe only the **1–2 highest-risk assumptions** with **1–3 targeted semantic faults each** (expand only if findings change Top-3 priority or release verdict). Output a **Quality Scorecard** only for real repo risk domains (`Covered` / `Hollow` / `Missing` / `N/A`, no padding) backed by exact `file:line` evidence and the top 1–3 structural upgrades.
- **Mode B — Targeted QA Execution**: go straight to **Discover → Reproduce → Verify**, land the minimal native test/reproducer, and verify test liveness via native mutation tools or `patches` when test strength is in question; separate target-contract violations, incidental findings, and test gaps, and block only on demonstrated impact against the requested contract.

The two commands for choosing and testing a strategy are `map` and `patches`. For deterministic simulation receipts, the CLI also provides [`runtwice audit`](https://github.com/RunTwice/runtwice/blob/main/docs/audit.md).
1. **Map verification paradigms** (16 topics, `entry` → `core` → `systems`, S/M/L scaling; load one playbook on demand):
   `runtwice map [topic]`
2. **Prove tests catch real semantic faults** (timeout-guarded cross-language fallback; hardlink copy for unpatched files so tests must not mutate unpatched repo files in place; `compile_error` never falsely counted as `killed`):
   `runtwice patches <faults.json_or_-> --root . [--build-cmd '<cmd>'] --test-cmd '<cmd>' [--timeout 60] [--check] --json`
   - Patch JSON: `[{"id":"...","file":"path/to/file","find":"exact unique snippet","replace":"mutated snippet"}]`. On `find_not_found`, read `errors[].candidates` (JSON-escaped exact source lines) and retry once. Use `--check` to batch-validate patches before running tests.

Exit codes: `0` pass · `1` fail · `2` inconclusive/invalid.
