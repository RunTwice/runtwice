---
name: runtwice
description: Use when choosing what to test after a code change or on an unfamiliar module, finding blind spots behind passing tests, combining test methods from system behavior, or getting faster feedback from a slow suite.
---

# RunTwice

## Orient first

Start from the user's question, core source files, existing tests, and delivery config (tag candidate paths as `default`, `optional`, `test-only`, or `unknown`). Prioritize explicitly requested targets first, then the default production path.

For a one-shot review, share a 3-line default scope note (primary targets, deferred items, how to steer) and start immediately. If a single focused native test settles the question, run it, confirm the intended cases executed, and report the result.

## Jump in one command to a blind-spot checklist

After reading the target source (or right after confirming a first obvious bug, before wrapping up), run **one direct card command** matching what you saw—cards carry concrete, counterintuitive blind-spot checklists rather than general definitions:

| What you just saw in code or tests | Load one checklist (1 command) |
| --- | --- |
| Passing suite, deciding what to probe next | `runtwice map compose` |
| Writes, rollbacks, exceptions, caches, or downstream callers | `runtwice map invariants` |
| Options/config defaults vs overrides, normalizers, or stateful lifecycles | `runtwice map property` |
| Equivalent paths, caches, peer instances, or order/reuse invariance | `runtwice map differential` |
| Concurrent edits, locks, async callbacks, or operation histories | `runtwice map concurrency` |
| Timers, TTL expiry, retries, partial writes, or restart recovery | `runtwice map dst` |
| Need proof existing assertions catch a plausible mistake | `runtwice map mutation` |
| Small explicit state machine or data-scale complexity | `runtwice map formal` / `runtwice map perf` |

Shortcut aliases also work directly: `stateful`, `combinatorial`, `semantic`, `metamorphic`, `consistency`, `recovery`, `temporal`, `history`.

## Reassess after each result

After each observation, choose the next highest-value step (repair reachability, scan a second blind-spot category, shrink and replay a counterexample, or stop). Check assertion strength with `runtwice patches` and simulation receipts with `runtwice audit`.

## Report clearly

Use `candidate`, `confirmed`, `no_violation_observed`, `blocked`, or `inconclusive`. Group findings by root cause, list exact commands, scope, default-path relevance, and untested items, and land regression tests in the target repo only when editing is authorized.
