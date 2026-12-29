# Does asking an agent to order tests pay off?

**A separate planning call cost more than it saved in all three short cases.** In the SQLite example, the agent moved an informative failure from third to first. That saved 0.43 seconds of test time. Starting the client and waiting for a ranking took 25.44 seconds.

## What we measured

The table shows median wall time in seconds to the first assertion that exposed the known mistake. Each cell includes the position of that failure. The final column is the cost of the single independent agent call, excluded from the preceding column. Each order ran to completion.

| Case | Existing order | Shortest first | Agent order | Planning |
| --- | ---: | ---: | ---: | ---: |
| [Cart discount](../examples/03-order-independence/README.md) | 0.730 (5/6) | 0.414 (3/6) | 0.441 (3/6) | 25.613 |
| [SQLite retry](../examples/04-retry-after-commit/README.md) | 0.611 (3/5) | 0.620 (3/5) | 0.177 (1/5) | 25.435 |
| [RunTwice dual audit](history.md) | 2.389 (7/9) | 1.80 (6/9) | 3.47 (9/9) | 31.14 |

For the two teaching examples, we also tried including a summary of the skill's prioritization advice, without the worked example. The first relevant failure came fourth for the cart (0.586 s) and first for SQLite (0.189 s). The short prompt showed no added advantage here. This did not test automatic skill discovery.

## A real failure the ranking delayed

[PR #6](https://github.com/RunTwice/runtwice/pull/6) fixed a case where two matching simulation trace samples hid a second run with zero independent checks. The agent treated the two zero-check cases as near duplicates. Only the **second** exposed the regression. The proposed order put it last.

For this case the same nine checks together in one Python command took 2.06 seconds on the affected revision and 2.08 seconds on the fix. Separate processes cost extra even before ranking. When an entire group is cheap, keep it together.

## How to compare orders on your project

1. Select a historical fix. Use the same tests on both revisions. Confirm that the broken version fails at a relevant assertion and the fix passes with a neighboring control.
2. Give the agent a change summary, the behavior to protect, test names and typical costs. Hide the failing labels. Record its order **before** running the broken revision. Compare with the existing order and shortest first.
3. Keep worker counts and setup comparable. Include incremental planning time, queueing and shared fixtures. When tests run in parallel, measure actual elapsed time. Summing job lengths overstates the wait.
4. Finish the suite. Compare failures exposed, time to the first useful failure, total runner time and time to a complete green result. Keep unresolved failures separate. Missing tests can make a faster run misleading.

## Limits of this pilot

Windows, Python 3.12.16, agy 1.6.4, Gemini Neon Low. One order per prompt, with the test runs repeated four times per order for the two examples and three times for the historical case. Timings include Python process startup for each item. We reused timing samples from the fixed implementation across strategies. Collecting those samples, choosing the case and consuming model tokens also have costs.

The cart used the four original examples followed by the swap and split-total checks. SQLite used the five cases in the model's order. For [a677715](https://github.com/RunTwice/runtwice/commit/a677715c077a5cf1d09b2831b8d9c4b80e34c374) and [9b12dca](https://github.com/RunTwice/runtwice/commit/9b12dca13c11e4472dc34214c6a5adb05e7bc2f0), we used four receipt checks and five paired reports with assertions compatible with both revisions. The affected build failed one check and the fix passed all nine. This is a small observation on local tests. Long CI pipelines, concurrent execution and the incremental planning cost of an already running agent remain open questions.
