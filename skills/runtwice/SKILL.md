---
name: runtwice
description: Use when reviewing a PR, verifying a bug fix, checking whether passing tests catch regressions, or assessing a repository's test coverage and CI gates.
---

# RunTwice

Read the diff, relevant code and tests. Name the most consequential behavior that could break, who would notice, and the observation that would disprove your expectation. Derive the expected result from the contract or an independent example. For trivial edits, run the focused native check and stop.

## Choose one scope

- **Mode A — Global Quality Assessment.** Trace CI triggers, test discovery and failure propagation through required checks. Probe the 1–2 riskiest assumptions with 1–3 faults each within budget. Rate relevant areas Covered / Hollow / Missing / N/A with file and line evidence. Mark unexamined areas unverified. Rank up to three improvements.
- **Mode B — Targeted QA Execution.** For one change, follow Discover → Reproduce → Verify. Choose the smallest test that exercises the real path. For a fix, run the same regression test on the original and revised code. Check that it fails for the expected reason before and passes after. Keep a nearby case that should still work. If either revision is unavailable, say which side is unverified.

## Check the evidence

Prefer existing native tests, mutation or fuzz scripts with explicit timeouts. Use `runtwice map` to choose a method and `runtwice map <topic>` for one playbook. Confirm the intended test ran and reached the changed code and assertion. A skipped test or empty suite gives no evidence.

- **Test strength.** Start green. Inject one plausible mistake at a time. Use `[{"id":"boundary","file":"pricing.py","find":"total >= 100","replace":"total > 100"}]` as a pattern. `runtwice patches faults.json --check --json` validates exact matches only. Run `runtwice patches faults.json --test-cmd '<focused command>' --timeout 15 --budget 60 --json`. Unpatched files may be hardlinked. Avoid commands that overwrite them in place. For pnpm/yarn/npm workspaces, pass the monorepo root as `--root` and filter the package in `--test-cmd`.
- **Read each result.** Tie each kill to the intended failure. Compare `tested` with `total_patches`. A survivor takes precedence (`fail`), even in a partial batch. Report unfinished work, timeouts, build errors and unattributed failures as inconclusive. A killed mutation shows sensitivity to that fault only. It cannot establish that a real bug was fixed.
- **Simulation.** For fault injection, use `runtwice audit receipt.json --require-faults --json`. Check seed counts, calls to real code, independent checks and the intended fault site. With `--run` and `--determinism-check`, require valid evidence from both runs and matching trace hashes.

Report the risk, exact commands, controls, observed outcomes and what remains unverified. Separate a confirmed regression from a test gap or an incidental finding. [PR template and example](https://github.com/RunTwice/runtwice/blob/main/docs/agent-review.md)
