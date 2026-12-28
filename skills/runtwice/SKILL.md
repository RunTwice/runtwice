---
name: runtwice
description: Use when checking whether passing tests catch real regressions, verifying a bug fix with before/after execution, or selecting a minimal verification experiment.
---

# RunTwice

- Start from the user's contract and inspect existing tests and CI first.
- Prefer the simplest **real execution** that settles the question. Never report diff-only speculation as a confirmed bug.
- Use independent oracles and controls: broken/base fails for the expected reason, fixed/intact passes, and an adjacent case still works.
- Skip `runtwice` whenever a direct native check answers the question faster and more reliably.

## When RunTwice helps

- **Test strength (`runtwice patches`).** When green tests might miss a plausible mistake, inject 1–5 semantic faults in an isolated copy: `runtwice patches faults.json --root . --test-cmd '<focused cmd>' --json` (`--check` validates syntax/matches only). For workspace monorepos, pass the monorepo root as `--root` and filter the package in `--test-cmd`. A survivor fails (`fail`); compile errors, timeouts, zero-test/skipped runs, partial batches, or unattributed exits are `inconclusive`.
- **Method cards (`runtwice map`).** Load `runtwice map <topic>` only on demand when a specialized technique (differential, property, fuzz, concurrency, DST, compat, E2E) materially helps. Discover mature OSS tools from repo CI first, then search GitHub/package registries by `<language> + <verification primitive>`.
- **Simulation receipts (`runtwice audit`).** Optional JSON schema/counter checker for DST/fault-injection runners (`--require-faults`, `--determinism-check`). A valid receipt checks reported counters only—inspect the driver to verify real SUT calls and oracles.

## Reporting

Separate `hypothesis`, `observed`, `confirmed`, `test gap`, and `unverified`. Cite exact commands, controls, observed failures/assertions, and any missing environment or skipped scope.
