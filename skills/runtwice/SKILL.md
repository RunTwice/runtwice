---
name: runtwice
description: Use when choosing what to test after a code change or on an unfamiliar module, finding blind spots behind passing tests, combining test methods from system behavior, or getting faster feedback from a slow suite.
---

# RunTwice

## Orient quickly

Start from the user's question, diff, existing tests, and delivery config (tag candidate paths as `default`, `optional`, `test-only`, or `unknown`). Prioritize explicitly requested targets first, then the default production path.

For a one-shot review, share a 3-line default scope note (primary targets, deferred items, how to steer) and start immediately. If a single focused native test settles the question, run it, confirm the intended cases executed, and report the result.

## Load focused methods on demand via `runtwice map`

When passing tests may still hide blind spots, or when deciding how to combine methods and allocate effort, run `runtwice map` to browse system-behavior cues—or load one relevant card directly before writing new tests:

- Canonical cards: `compose`, `invariants`, `property`, `differential`, `concurrency`, `dst`, `formal`, `perf`, `mutation`, `baseline`, `e2e`, `fuzz`, `security`, `compat`, `interop`, `usability`
- Shortcut aliases: `stateful`, `metamorphic`, `semantic`, `combinatorial`, `recovery`, `temporal`, `consistency`, `history`

Follow the loaded card's minimal experiment, independent oracle, composition tips, and switch/stop criteria using project-native tools.

## Reassess and verify

After each result, choose the next highest-value step (repair reachability, probe a downstream consumer, switch method, shrink and replay a counterexample, or stop). Check assertion strength with `runtwice patches` and simulation receipts with `runtwice audit`.

## Report clearly

Use `candidate`, `confirmed`, `no_violation_observed`, `blocked`, or `inconclusive`. Group findings by root cause, list exact commands, scope, default-path relevance, and untested items, and land regression tests in the target repo only when editing is authorized.
