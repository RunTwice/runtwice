<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
    <img alt="RunTwice" src="assets/logo-light.svg" width="184">
  </picture>
</p>

<p align="center">
  <strong>English</strong> ·
  <a href="docs/zh-CN/README.md">简体中文</a> ·
  <a href="docs/zh-TW/README.md">繁體中文</a> ·
  <a href="docs/ja/README.md">日本語</a> ·
  <a href="docs/ko/README.md">한국어</a> ·
  <a href="docs/es/README.md">Español</a> ·
  <a href="docs/fr/README.md">Français</a> ·
  <a href="docs/de/README.md">Deutsch</a> ·
  <a href="docs/pt-BR/README.md">Português (Brasil)</a>
</p>

# Catch regressions earlier with the tests you already have.

**RunTwice** is a testing toolkit for developers and coding agents. It pairs your project's test runner with an installable skill, 16 method cards and targeted checks. Start with a change and a question. Your agent chooses which tests to run first and where a different approach could reveal a missed bug.

For example, a database change splits a stock update and its receipt into two commits. A normal order passes. So does retrying after the final commit. **Disconnect between the writes** and the retry deducts stock twice. [Replay the five cases in SQLite](examples/04-retry-after-commit/README.md).

[Quickstart](#quick-start) · [Which test should run first?](https://runtwice.github.io/runtwice/test-prioritization/) · [Website](https://runtwice.github.io/runtwice/) · [Releases](https://github.com/RunTwice/runtwice/releases) · [CI](https://github.com/RunTwice/runtwice/actions/workflows/ci.yml) · [MIT](LICENSE) · [Agent guide](llms.txt)

<a id="quick-start"></a>

## Try it on your next change

From your project root with Git, [uv](https://docs.astral.sh/uv/) and Python 3.10+ installed, run these two commands.

```sh
uv tool install git+https://github.com/RunTwice/runtwice.git@v0.5.0
runtwice map --install-skill
```

The second command writes `.agents/skills/runtwice/SKILL.md`. Review local edits before reinstalling. Ask your coding agent to use the skill.

> I have 60 seconds for a first check. Look at this change and our existing tests. Run the check most likely to catch a costly mistake early. Explain why it came first, what ran and what still needs CI.

The agent decides what to run. The CLI does not automatically schedule tests or enforce this time window. Keep required CI in place. For a quick check, the best next step may be a single native test.

These commands install [v0.5.0](https://github.com/RunTwice/runtwice/releases/tag/v0.5.0). [Upgrading from 0.3?](docs/migration-0.5.md) Check the new method card JSON field and refresh the project skill.

## Start with the problem

| What is slowing you down? | What to try | First step |
| --- | --- | --- |
| The full suite takes too long. | Rank by the risk each check uniquely covers and the time to a useful result. Include planning, builds and fixtures. | `runtwice map compose` · [SQLite retry](examples/04-retry-after-commit/README.md) |
| Green tests may hide cross-tx or lifecycle bugs. | The tests you already have may be exercising behavior nobody is checking. Observe them with a temporary stack-native probe before building new fixtures. | `runtwice map invariants` · `runtwice map concurrency` |
| There are too many input combinations or two paths should agree. | Constrain generators to valid domain inputs, add an independent oracle, and let an existing engine search and shrink. | `runtwice map property` · `runtwice map differential` · [Cart example](examples/03-order-independence/README.md) |
| AI-written tests pass but bugs still ship. | Replay the original bug or introduce a plausible mistake in a copy. Check which assertion catches it. | `runtwice patches --demo` |
| A recovery bug takes hours to reproduce. | Model a small set of transitions, then replay the failing sequence against the implementation. | `runtwice map formal` · `runtwice map dst` |
| A query gets slow only as data grows. | Compare rows scanned and elapsed time across relevant sizes and distributions. | `runtwice map perf` |

Use `runtwice map` to [browse all 16 methods](#verification-map). Cards guide the agent to tools in your project. Specialized runners and solvers are separate.

## Field guides

- [LayerFS field test: 5 FUSE journeys passed, 3 of 10 mutants survived](https://runtwice.github.io/runtwice/layerfs-field-test/)
- [One-hop SKILL.md routing: 0/6 to 9/9 card loads, tied 7/9 recall](https://runtwice.github.io/runtwice/one-hop-skill/)
- [We saved 0.43 seconds of testing and spent 25 seconds choosing the order](https://runtwice.github.io/runtwice/agent-test-order/)
- [Why do passing AI-written tests miss regressions?](https://runtwice.github.io/runtwice/stronger-tests/)
- [How to verify a fix against a real regression](https://runtwice.github.io/runtwice/verify-a-fix/)
- [Find missing or repeated rows in SQLite pagination](https://runtwice.github.io/runtwice/sqlite-pagination/)

## Try targeted mutation testing

Orders of 100 or more get 10% off. Change `>= 100` to `> 100` and exactly one order total loses the discount. Would your tests notice?

`runtwice patches` runs your tests on the original code, applies a change you supply in a temporary copy, then reruns the tests.

| Order totals tested | Did the tests catch the bug? | Result from `runtwice patches` |
| --- | --- | --- |
| 50 and 200 | No. Both totals still look correct. | `survived: 1` · exit 1 |
| 99, 100 and 200 | Yes. At 100, the test expected 90 and got 100. | `killed: 1` · exit 0 |

Run the bundled example without setting up a project.

```sh
runtwice patches --demo
```

The demo runs both comparisons. It exits 0 when the weak suite misses the bug **and** the strong suite catches it. This checks the example only. [Inspect the mutation and rerun each suite](examples/01-catch-a-real-bug/README.md).

## Use RunTwice on your project

With pip, install `pip install git+https://github.com/RunTwice/runtwice.git@v0.5.0` in a virtual environment. The CLI uses only the standard library. Your project still needs its usual build tools and test dependencies.

| Question | Command | What you supply |
| --- | --- | --- |
| Would these tests catch a specific regression? | [`runtwice patches`](docs/patches.md) | A patch list, a project directory and your test command. |
| What experiment, oracle or pitfall applies to this risk? | `runtwice map` | An optional [method card topic](#verification-map). Inspect the repo first and search the ecosystem when a gap remains. |
| Is a simulation receipt structurally valid and consistent? | [`runtwice audit`](docs/audit.md) | Optional, language-agnostic JSON receipt checker (checks reported schema/counters, not SUT correctness). |

### Working with a coding agent

Use `runtwice map --check` to compare the installed skill with the bundled version. For a personal installation, choose `--client codex`, `--client claude` or `--client gemini` on both install and check commands. [Review template and worked example](docs/agent-review.md) · [Migration from 0.2](docs/migration-0.3.md)

### Optional: checking simulation receipts

The [second example](examples/02-reject-a-false-green/README.md) reports 200 passing seeds and 1,800 calls to the system under test, yet records zero independent checks and zero injected faults. With faults required, `audit` returns `false_green_rejected`.

```sh
bash examples/02-reject-a-false-green/run.sh
```

## What the results tell you

- A survivor fails the batch. Without a survivor, untested patches, timeouts, compile errors or unrecognized failures make the run inconclusive. `patches --check` validates the patch definitions only.
- A caught mutation is evidence for the exact change you supplied. Check that the right assertion failed. Review any timeouts, build errors or untested patches separately.
- Source and test files are isolated via copy-on-write reflink when supported or real file copies (never hardlinked). Dependency directories (`node_modules`, `.venv`, `venv`) remain symlinked. Use `--test-report go-json|vitest-json|summary --require-execution` to reject zero-test or skipped runs, and `--cargo-cache run` for a per-run exclusive Rust target directory.
- `audit` validates counters reported by the runner; it cannot independently prove that the system under test ran or that the oracle checked the right contract. For deterministic simulation testing (DST), [compare repeated runs or replay a failure](docs/audit.md).

<a id="the-16-topic-verification-map"></a>

## Verification map

Use `runtwice map` to browse 16 lightweight method cards (`runtwice map <topic>` loads one on demand). Each card describes when to use a method, a small experiment, an independent check, common mistakes and how to find relevant tools.

| Tier | Topic | Blind spot ordinary tests miss | Discovery cues |
| --- | --- | --- | --- |
| `entry` | `compose` | Slow feedback and uncertain test scope | `runtwice map`, `runtwice patches`, `project CI` |
| `entry` | `baseline` | Zero tests or mock-only smoke checks | `native test runner <lang>`, `runtwice patches` |
| `entry` | `mutation` | False-green tests on changed logic | `runtwice patches`, `mutation testing <lang>` |
| `entry` | `property` | Edge cases in codecs, math, stateful APIs | `property-based testing <lang>`, `stateful model testing <lang>` |
| `entry` | `e2e` | UI/backend drift, hung retries, 5xx | `browser e2e <stack>`, `network fault interception` |
| `entry` | `usability` | Confusing `--help`, cryptic errors, a11y gaps | `fresh-session CLI/API trial`, `accessibility checker <stack>` |
| `core` | `fuzz` | Deep guarded parser / API crashes | `coverage-guided fuzzer <lang>`, `API schema fuzzer` |
| `core` | `differential` | Silent wrong results across dual paths | `differential testing <lang>`, `reference implementation` |
| `core` | `invariants` | Over-mocked seams, idempotency, leaks | `ephemeral dependency harness`, `fault proxy <protocol>` |
| `core` | `security` | IDOR, auth bypass, injection, secrets | `SAST / secret scanner <lang>`, `dependency audit <lang>` |
| `core` | `perf` | Skewed-input cliffs, N+1 amplification | `statistical microbenchmark <lang>`, `work-counter profiling` |
| `core` | `compat` | Old persisted data / upgrade breaks | `schema breaking check <format>`, `dual-revision worktree test` |
| `core` | `interop` | Edge encodings, 429/503 upstream glitches | `HTTP/storage fault proxy`, `independent parser <format>` |
| `systems` | `formal` | Deadlocks, ACL / arithmetic edge leaks | `SMT solver <lang>`, `state-machine model checker` |
| `systems` | `concurrency` | Microsecond thread/async race windows | `race detector <lang>`, `deterministic scheduler / interleaving <lang>` |
| `systems` | `dst` | Multi-step timer/retry/crash corruption | `runtwice audit`, `deterministic simulation testing <lang>` |

[Documentation](docs/README.md) · [Migrating from 0.1.x](docs/migration-0.2.md)

## Does ranking tests save time?

In a [small prioritization pilot](benchmarks/prioritization.md), an agent moved the SQLite failure from third to first. The tests exposed it in 0.18 seconds instead of 0.61, but a separate planning call took 25 seconds. For a small suite, run it directly. For long suites, [compare the cost of swapping two groups](https://runtwice.github.io/runtwice/test-prioritization/#calculator).

## How we check RunTwice

[Run ten offline cases](benchmarks/README.md) covering missed regressions, incomplete batches and repeated simulations. The optional agent evaluation compares the same tasks with native checks, skill guidance and CLI evidence. [Contribute a missed case](https://github.com/RunTwice/.github/issues/new?template=verification_case.yml).
