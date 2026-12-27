<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
    <img alt="RunTwice" src="assets/logo-light.svg" width="184">
  </picture>
</p>

# Would your tests catch the bug if it came back?

An AI coding agent can write a change and its tests in minutes. If both share the same mistaken assumption, the tests can pass while the bug ships.

**RunTwice** helps developers and coding agents choose checks that match the risk of a change. Use the CLI to explore testing strategies, check whether a specific regression slips past your tests, or audit the results of a deterministic simulation.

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
| Which testing strategy fits this risk? | `runtwice map` | An optional [playbook topic](#verification-map). You or your agent inspect the code and pick a strategy. |
| Would these tests catch a specific regression? | [`runtwice patches`](docs/patches.md) | A patch list, a project directory and your test command. |
| What did a passing simulation actually check? | [`runtwice audit`](docs/audit.md) | A compatible JSON report (a *receipt*) or a command that writes one. |

### Two ways to work with a coding agent

From your project root, run `runtwice map --install-skill` to install the bundled agent skill at `.agents/skills/runtwice/SKILL.md`. Try one of these requests.

**Review the project.** “Trace what CI actually runs and how it reports failures. Pick the two riskiest assumptions in our tests. Show me which checks would catch a regression, cite the files and lines, and recommend the first fix.”

**Verify one change.** “Review the discount change in this PR. Check the exact threshold against the pricing rule. Show me a test that fails when you reintroduce the old bug and passes with the fix.”

For a simple edit, run the existing focused test directly. For a higher-risk change, keep the failing input, the expected result and the command a reviewer can rerun.

Use `runtwice map --check` to compare the installed skill with the CLI's bundled version. Review local edits before reinstalling. [Review template and worked example](docs/agent-review.md) · [Migration from 0.2](docs/migration-0.3.md)

### How can 200 passing simulations fail an audit?

The [second example](examples/02-reject-a-false-green/README.md) reports 200 passing seeds and 1,800 calls to the system under test. It records zero independent checks and zero injected faults. With faults required, `audit` returns `false_green_rejected`. Run the two samples from a source checkout with Bash and `python3`.

```sh
bash examples/02-reject-a-false-green/run.sh
```

## What the results tell you

- A survivor fails the batch. Without a survivor, untested patches, timeouts, compile errors or unrecognized failures make the run inconclusive. `patches --check` validates the patch definitions only.
- A caught mutation is evidence for the exact change you supplied. Check that the right assertion failed. Review any timeouts, build errors or untested patches separately.
- Unchanged files may be hardlinked to your working tree. Use build and test commands that leave those files intact.
- The audit relies on counters reported by the runner. Inspect the driver to check what it counted. For deterministic simulation testing (DST), [compare repeated runs or replay a failure](docs/audit.md).

<a id="the-16-topic-verification-map"></a>

## Verification map

Use `runtwice map` to browse 16 topics. Each playbook suggests tools to run in their own environment.

| Tier | Topic | Blind spot ordinary tests miss | Recommended OSS / built-in |
| --- | --- | --- | --- |
| `entry` | `compose` | Wrong effort level / tool choice | `runtwice map`, `runtwice patches`, `runtwice audit` |
| `entry` | `baseline` | Zero tests or mock-only smoke checks | `pytest`, `vitest`, `go test`, `cargo test`, `runtwice patches` |
| `entry` | `mutation` | False-green tests on changed logic | `runtwice patches`, `mutmut`, `Stryker`, `cargo-mutants`, `gremlins` |
| `entry` | `property` | Edge cases in codecs, math, stateful APIs | `Hypothesis`, `fast-check`, `rapid`, `proptest` |
| `entry` | `e2e` | UI/backend drift, hung retries, 5xx | `Playwright`, `Cypress`, `runtwice patches` |
| `entry` | `usability` | Confusing `--help`, cryptic errors, a11y gaps | blind-agent DX trial, `Playwright`, `axe-core` |
| `core` | `fuzz` | Deep guarded parser / OpenAPI crashes | `go test -fuzz`, `Schemathesis`, `Atheris`, `cargo-fuzz`, `libFuzzer` |
| `core` | `differential` | Silent wrong results across dual paths | `Hypothesis`, `rapid`, `fast-check`, `proptest` |
| `core` | `invariants` | Over-mocked seams, idempotency, leaks | `Testcontainers`, `Toxiproxy`, state ledgers |
| `core` | `security` | IDOR, auth bypass, injection, secrets | `semgrep`, `gitleaks`, `trivy`, `Schemathesis`, `z3-solver` |
| `core` | `perf` | Skewed-input cliffs, N+1 amplification | `hyperfine`, `pytest-benchmark`, `go test -bench`, `criterion` |
| `core` | `compat` | Old persisted data / upgrade breaks | `buf`, `jsonschema`, `git worktree` |
| `core` | `interop` | Edge encodings, 429/503 upstream glitches | `Toxiproxy`, `DuckDB`, `PyArrow`, independent parsers |
| `systems` | `formal` | Deadlocks, ACL / arithmetic edge leaks | `z3-solver`, `Quint`, `TLC / Apalache`, `CrossHair`, `Kani` |
| `systems` | `concurrency` | Microsecond thread/async race windows | [`RunTwice/racepin`](https://github.com/RunTwice/racepin), `testing/synctest`, `Frontrun`, `loom`, `Fray`, `rr` |
| `systems` | `dst` | Multi-step timer/retry/crash corruption | `runtwice audit`, [`RunTwice/subsim`](https://github.com/RunTwice/subsim), `turmoil`/`madsim`, `testing/synctest`, `OpenDST`/`Tickloom`, `detloop`, `Chronos`, `Shadow` |

[Documentation](docs/README.md) · [Migrating from 0.1.x](docs/migration-0.2.md)

## How we check RunTwice

[Run ten offline cases](benchmarks/README.md) covering missed regressions, incomplete batches and repeated simulations. The optional agent evaluation compares the same tasks with native checks, skill guidance and CLI evidence. [Contribute a missed case](https://github.com/RunTwice/.github/issues/new?template=verification_case.yml).

## More from [RunTwice](https://github.com/RunTwice)

- [racepin](https://github.com/RunTwice/racepin) helps reproduce a suspected thread race in an existing Linux x86_64 binary.
- [subsim](https://github.com/RunTwice/subsim) simulates crashes and network partitions in C++17 modules.
