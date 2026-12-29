# What should I run first?

**Trigger**

A full regression run is slow, the change crosses modules, or the user has a limited feedback window.

**Minimal real experiment**

1. Name the changed behavior and one neighboring case that should stay unchanged. Trace both to existing tests using the diff, callers, fixtures and CI. Check for a repository-provided affected-target command.
2. Rank by likely new information for this decision. Favor a direct check for a high-impact regression over redundant or flaky checks. Weigh this against incremental time, including planning, builds and fixtures. Reuse compatible setup. An expensive end-to-end test may be the only check of a critical behavior. Use observed timings where available and label estimates.
3. Run the focused command. Verify the intended cases ran. On a relevant failure, record the assertion and input. On a pass, spend remaining time on the next distinct risk. For shared configuration, common dependencies or uncertain reach, widen the scope.
4. Leave required CI in place. Report elapsed time, remaining checks and the reason for deferring each. A time budget is a planning constraint for the agent. This card schedules no jobs.

**Example**

A change splits a stock update and its receipt into separate writes. A normal order and a retry after the final commit could both pass. Try a reconnect between the two writes first, then the normal order as a control. Expect one deduction and one receipt. If a layer is expensive to start, run the related cases together. Reconsider the next test after each result.

**When reordering cannot pay off**

If a 22-second test group runs before a 20-minute group, moving the long group first saves at most 22 seconds when only that group fails. An extra 23 seconds of blocking planning would consume the entire gain. Try a targeted case from the long group while the rest of CI proceeds. Compare actual timelines for parallel jobs.

**Independent oracle**

For a fix, compare the same input with a documented rule on both revisions. If a new test claims to improve detection, compare the original and expanded suites against the same two implementations.

| Test suite | Broken revision or injected mistake | Intact implementation |
| --- | --- | --- |
| Existing tests | A pass identifies a possible gap | Must pass |
| With the new regression test | Expect a failure at the target assertion | Must pass |

Keep the neighboring control green on both versions. If the original suite already caught the problem, consider running that test earlier. Label simulated faults separately.

**False-green and false-positive pitfalls**

Do not drop checks as duplicates based on similar names. A check on the second attempt may be the only one that exposes lost state. A filter may select zero cases. Setup errors, skipped tests and unrelated failures leave the question open. A fast pass cannot certify the deferred suite. Never infer a speedup by comparing runs with different scopes without reporting the difference.

**Ecosystem discovery**

Look for test filters, dependency graphs, CI timings and fixture helpers in the project first. Many input combinations suggest `runtwice map property`. Equivalent old and new paths suggest `runtwice map differential`. Use `runtwice map mutation` if you need evidence that a test detects a specific mistake.
