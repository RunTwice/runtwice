# Migrating from RunTwice 0.2 to 0.3

A green result should cover the whole verification request. This version keeps `map`, `patches` and `audit`, but some commands that previously returned exit 0 now return 2. Review scripts that assume every nonzero exit identifies an application bug.

## Mutation batches

| Observed results | Verdict | Exit |
| --- | --- | --- |
| All requested mutations triggered recognizable test failures | `pass` | 0 |
| At least one mutation survived | `fail` | 1 |
| No survivors, but there was an untested patch, timeout, build error or unexplained process failure | `inconclusive` | 2 |
| Invalid patch input or broken baseline | `invalid` | 2 |

One survivor is enough to show a gap. Still report any unfinished work. Read `tested`, `total_patches`, `budget_stopped`, `untested_ids` and the new `unattributed` count. Individual `results[].outcome` values can now include `unattributed`. Custom runners that only return a nonzero status should preserve the actual named assertion failure in their output. Review the failure against the intended behavior.

`patches --check` only checks patch definitions and exact matches. It sets `checked_only`. `patches --demo` only checks the example and sets `demo`. A successful invocation in either mode gives no verdict on your own test suite.

## Simulation reports

`audit --run ... --determinism-check` applies the same requirements to both reports before comparing recorded traces. Inspect `failed_run` on failure and `second_audit` when a second report could be read. A matching sample cannot compensate for an unexercised system or missing independent checks.

`--require-trace-hash` is enforced with `--run` as well as in offline mode. Supply `--determinism-check` only with `--run`. Replay uses recorded settings. The CLI rejects extra receipt requirements in replay mode. Audit a new report separately if requirements change. A successful replay may reproduce the original failure. Read `verdict` and `replay_status` before declaring a fix.

## Upgrade and check the agent skill

```sh
uv tool install --force git+https://github.com/RunTwice/runtwice.git@v0.3.0
runtwice --version
runtwice patches --demo
runtwice map --install-skill --dry-run
```

Review the reported destination and preserve local edits. From the project root, run `runtwice map --install-skill` and then `runtwice map --check`. Use the same `--client` or `--target-dir` for all three skill commands.

[Patch reports](patches.md) · [Simulation reports](audit.md) · [Review template](agent-review.md)
