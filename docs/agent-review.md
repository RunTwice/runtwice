# How to review a change with RunTwice

Start with a question a reviewer can check. If the change is wrong, which input will expose it and what should the user see? Pick the smallest test that reaches the changed behavior. The [RunTwice skill](../skills/runtwice/SKILL.md) gives a coding agent the same review process.

## Which check earns the first minute?

Pick an existing check that can expose a serious mistake in this change. Consider which behaviors each test covers that the others miss, how reliably it signals a real failure, and what it costs to get that answer. Include planning, builds and fixtures. Use the project's own dependency information and timing history where available. Skip planning when a single cheap check settles the question.

For a [transaction retry](../examples/04-retry-after-commit/README.md), the changed boundary is between the stock update and writing the receipt. Start by interrupting that boundary. Then verify a normal order and a lost reply after commit. A long cluster test still matters for failover, which this local experiment cannot exercise.

For a [cart discount](../examples/03-order-independence/README.md), generate pairs around the threshold and swap them. Save one counterexample as a regression. Also check the actual amount due, since both permutations can agree on a wrong answer.

After each result, decide what uncertainty remains. Broaden the run for shared code or unclear impact. Keep required CI checks. To assess a new order, replay the same checks against the same broken and fixed revisions in the original order, shortest first and the proposed order. Compare time to the first relevant failing assertion **including decision time**, total runner time and missed failures. Treat a green run separately.

## Choose a comparison

| Question | What to hold constant | What to compare |
| --- | --- | --- |
| Did this change fix the reported bug? | Regression test, input, environment and expected behavior | Actual base and proposed revisions. Look for the expected failure on the base and a pass on the change. |
| Could the suite catch a plausible mistake? | Test command and environment | A passing baseline and a copy with one [injected fault](patches.md). Identify the failing assertion. |
| Did the simulator exercise the failure? | Required seeds, fault site and independent checks | [Audit the receipt](audit.md). For a determinism check, both runs must meet the requirements and their sample trace hashes must agree. |

For a fix, use a test that runs on both revisions. If the test is new, bring the test alone to an isolated copy of the base. A missing import, a build failure or a test that never ran cannot reproduce the reported behavior. Keep an adjacent case that should still pass on both revisions.

For a repository review, trace one important behavior through test discovery and the required CI job. Verify that a failing test would fail that job. Spend the remaining budget on the highest-impact gaps. Cite the workflow and test lines behind each conclusion.

## PR template

Copy this section into a PR. Include only checks you ran. Keep missing evidence visible.

```markdown
### Verification

- **Risk** — [User-visible failure, triggering input and expected result. Link the contract.]
- **Comparison** — [Base and proposed revisions, or baseline and injected fault. Name the control.]
- **Reproduce** — [Working directory, exact command, test name and any required seed.]
- **Observed** — [Actual result on each side, relevant assertion and control result.]
- **Cost** — [Why this check first, measured time including setup, and the next useful check.]
- **Completeness** — [Checks attempted / planned, skipped or inconclusive cases and why.]
- **Conclusion** — [What the comparison establishes and what remains unverified.]
```

## Example PR note for the discount tests

- **Risk** — The [pricing rule](../examples/01-catch-a-real-bug/pricing.py) promises 10% off starting at 100. A customer spending exactly 100 should pay 90.
- **Comparison** — The [injected fault](../examples/01-catch-a-real-bug/faults.json) changes `>= 100` to `> 100`. At 200 both versions still charge 180. At 100 the mutated version charges 100.
- **Reproduce** — From the repository root, run `bash examples/01-catch-a-real-bug/run.sh`. The [script](../examples/01-catch-a-real-bug/run.sh) runs each suite against the original code and the same fault.
- **Observed** — Both suites passed on the original code. The [happy-path test](../examples/01-catch-a-real-bug/test_weak.py) missed the fault (`survived`, exit 1). The [boundary test](../examples/01-catch-a-real-bug/test_strong.py) failed at `test_boundary_at_100` (`killed`, exit 0). The wrapper expects both outcomes.
- **Cost** — [Why this check first, measured time including setup, and the next useful check.]
- **Completeness** — Each suite attempted 1 of 1 planned mutations. Neither timed out.
- **Conclusion** — The boundary test detects this one-character mistake. We compared no production revisions, so a real fix remains unverified. Rounding rules were outside this check.

## When evidence is incomplete

For `patches`, separate preflight (`--check`) from execution. Compare `tested` with `total_patches`, inspect `untested_ids` and read each result. If one fault survives while another times out, report the survivor and the unresolved timeout. The batch fails. Without a survivor, a partial run, compilation error, timeout or unattributed failure makes the batch inconclusive. A failed baseline invalidates the comparison.

For `audit`, distinguish reproducing a failure from seeing it disappear after a change. Either can return exit 0. Read the verdict and verify the expected behavior before claiming a fix.
