# RunTwice documentation

[Try the CLI](https://runtwice.github.io/runtwice/) · [Review a change](agent-review.md) · [Run the benchmark](../benchmarks/README.md)

- [Measure the cost of ranking](https://runtwice.github.io/runtwice/agent-test-order/) — three timing comparisons
- [Check SQLite pagination](../examples/05-pagination/README.md) — compare a bounded model with 2,880 actual query sequences
- [Prioritize tests for a change](agent-review.md) — choose the first useful check and explain remaining scope
- [Swap two items](../examples/03-order-independence/README.md) — check an ordering property and a known price
- [Replay an interrupted transaction](../examples/04-retry-after-commit/README.md) — compare a small state model with SQLite

- [Upgrade from 0.3 to 0.4](migration-0.4.md) — method card JSON, execution evidence and workspace behavior
- [Moving from 0.2 to 0.3](migration-0.3.md) — incomplete batches, dual audits and JSON fields

- [`patches.md`](patches.md) — Cross-language semantic fault sandbox (`runtwice patches`)
- [`audit.md`](audit.md) — Anti-false-green DST receipt auditor, runner, and SHA-256 replayer (`runtwice audit`)
- [`migration-0.2.md`](migration-0.2.md) — Migrating from `0.1.x` to `0.2.0`
