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

# Prove that your tests catch the bugs that matter.

An AI coding agent can write a change and its tests in minutes. If both share the same mistaken assumption, CI stays green while the bug ships.

**RunTwice** is a small, cross-language CLI for verifying that your tests actually fail when critical behavior breaks. Its flagship command, `runtwice patches`, runs targeted semantic fault checks in an isolated temporary copy. Use `runtwice map` on demand for concise verification method cards that guide ecosystem discovery, or `runtwice audit` to check a language-agnostic simulation receipt schema.

[Quickstart](https://runtwice.github.io/runtwice/) · [Releases](https://github.com/RunTwice/runtwice/releases) · [CI](https://github.com/RunTwice/runtwice/actions/workflows/ci.yml) · [MIT](LICENSE) · [Agent guide](llms.txt)

<a id="quick-start"></a>

## Try targeted mutation testing

Orders of 100 or more get 10% off. Change `>= 100` to `> 100` and exactly one order total loses the discount. Would your tests notice?

`runtwice patches` runs your tests on the original code, applies a change you supply in a temporary copy, then reruns the tests.

| Order totals tested | Did the tests catch the bug? | Result from `runtwice patches` |
| --- | --- | --- |
| 50 and 200 | No. Both totals still look correct. | `survived: 1` · exit 1 |
| 99, 100 and 200 | Yes. At 100, the test expected 90 and got 100. | `killed: 1` · exit 0 |

With Git, [uv](https://docs.astral.sh/uv/) and Python 3.10+, try both suites in an isolated temporary directory.

```sh
uv tool install git+https://github.com/RunTwice/runtwice.git@v0.3.0
runtwice patches --demo
```

The demo runs both comparisons. It exits 0 when the weak suite misses the bug **and** the strong suite catches it. This checks the example only. [Inspect the mutation and rerun each suite](examples/01-catch-a-real-bug/README.md).

## Use RunTwice on your project

With pip, install `pip install git+https://github.com/RunTwice/runtwice.git@v0.3.0` in a virtual environment. The CLI uses only the standard library. Your project still needs its usual build tools and test dependencies.

| Question | Command | What you supply |
| --- | --- | --- |
| Would these tests catch a specific regression? | [`runtwice patches`](docs/patches.md) | A patch list, a project directory and your test command. |
| What experiment, oracle or pitfall applies to this risk? | `runtwice map` | An optional [method card topic](#verification-map). Inspect the repo first and search the ecosystem when a gap remains. |
| Is a simulation receipt structurally valid and consistent? | [`runtwice audit`](docs/audit.md) | Optional, language-agnostic JSON receipt checker (checks reported schema/counters, not SUT correctness). |

### Working with a coding agent

From your project root, run `runtwice map --install-skill` to install the slim bundled skill at `.agents/skills/runtwice/SKILL.md`. It encourages real execution, independent oracles and skipping RunTwice whenever a direct native check answers the question faster.

**Verify one change.** “Review the discount change in this PR. Check the exact threshold against the pricing rule. Show me a test that fails when you reintroduce the old bug and passes with the fix.”

**Assess test strength.** “Pick the two riskiest assumptions in our passing tests. Run targeted semantic faults to prove whether the tests catch them, and report what remains unverified.”

Use `runtwice map --check` to compare the installed skill with the CLI bundled version. Review local edits before reinstalling. [Review template and worked example](docs/agent-review.md) · [Migration from 0.2](docs/migration-0.3.md)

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

Use `runtwice map` to browse 16 lightweight method cards (`runtwice map <topic>` loads one on demand). Each card covers trigger, minimal real experiment, independent oracle, false-green pitfalls and ecosystem discovery cues rather than a static tool encyclopedia.

| Tier | Topic | Blind spot ordinary tests miss | Discovery cues |
| --- | --- | --- | --- |
| `entry` | `compose` | Speculative review or wrong verification scope | `runtwice map`, `runtwice patches`, `project CI` |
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

## How we check RunTwice

[Run ten offline cases](benchmarks/README.md) covering missed regressions, incomplete batches and repeated simulations. The optional agent evaluation compares the same tasks with native checks, skill guidance and CLI evidence. [Contribute a missed case](https://github.com/RunTwice/.github/issues/new?template=verification_case.yml).
