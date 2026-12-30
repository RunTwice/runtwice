---
name: runtwice
description: Use when choosing what to test after a code change or on an unfamiliar module, finding blind spots behind passing tests, combining test methods from system behavior, or getting faster feedback from a slow suite.
---

# RunTwice

Start from the user's question, the diff, existing tests, and CI. Trace how the code is actually delivered and configured so effort concentrates on the user's explicit request and the default production path.

## Orient on delivery reality

Before designing new checks, read deployment/runtime entry points and default config to tag candidate paths honestly by source evidence (`default`, `optional`, `test-only`, or `unknown`). Prioritize any path the user explicitly asked to verify; otherwise prioritize the default production path and keep secondary observations from optional or test-only paths separated.

For a one-shot request, share a 3-line default scope note (primary targets, deferred items, how to steer) and move right into testing so the user can redirect in one sentence if needed. If a single focused native test settles the question, run it, confirm the intended cases executed, and report the result.

## Choose and combine methods from system behavior

Match methods to what the code actually does, then load only the relevant card with `runtwice map <topic|alias>`:

- **Write feeds a cache, index, or worker** -> verify the real downstream consumer (outgoing request, routing, usage, or visible state), not only the stored row (`runtwice map invariants`, alias `semantic`).
- **Operations depend on earlier state** -> generate legal action sequences against the real implementation, check a small independent model per step, and shrink failures (`runtwice map property`, alias `stateful`).
- **Equivalent inputs, caches, or multiple instances** -> compare transformed runs or warm/fresh/peer readers against a known control (`runtwice map differential`, aliases `metamorphic`, `consistency`).
- **Many configuration dimensions** -> cover constrained pairwise or higher-order combinations (`runtwice map property`, alias `combinatorial`).
- **Concurrent edits, retries, expiry, or lost acks** -> control scheduling, virtual time, or interruption points and verify recovery and operation histories (`runtwice map concurrency`, `runtwice map dst`, aliases `history`, `temporal`, `recovery`).
- **Small explicit state space or scaling curve** -> run a bounded model (`runtwice map formal`) or work-count comparison (`runtwice map perf`), then confirm model findings on the real implementation.
- **Slow suite or suspected green-test gap** -> rank checks by unique risk vs incremental time (`runtwice map compose`), or challenge a test with one plausible fault (`runtwice patches faults.json --root . --test-cmd '<focused command>' --json`).

Design high-leverage tests by picking across six independent dimensions using project-native tools:

`behavior -> inputs/sequences -> state perturbation -> independent oracle -> downstream observation point -> mutation check`

Attach temporary, stack-native observers to existing suites when helpful; verify the probe fires on a known event, correlate strictly within one transaction/request/task lifetime, and clean up temporary files and hooks afterward.

## Reassess after each result

After every observation, pick the highest-leverage next step based on risk value, new coverage, oracle independence, state reachability, fixture reuse, and feedback cost:

- **Target trigger stayed silent** -> tighten reachability or confirm the path ran before scaling sample counts.
- **Counterexample appeared** -> shrink and replay it through a supported public entry point; when edits are authorized, land the minimal regression test or seed in the target repository (otherwise provide a standalone replay command).
- **Current method hit diminishing returns** -> shift to the next distinct risk (for example, from stored rows to a downstream consumer, or from single calls to interleaved sequences), keeping required CI intact.

## Report clear, honest evidence

Use consistent statuses: `candidate` (suspected violation awaiting supported-entry replay), `confirmed`, `no_violation_observed`, `blocked`, or `inconclusive` (for zero observations, skipped checks, unverified observers, or incomplete harness runs). Thoroughly verifying a core target path and reporting a repeatable `no_violation_observed` outcome is a high-value result on its own.

State the exact command, scope, elapsed time if measured, reproduction path relative to default delivery, key assertion/observation, and remaining open items. Group findings that share one root cause together, label simulated mutations separately from real regressions, and land regression assets in the target codebase when editing is authorized.
