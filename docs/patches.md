# Targeted mutation testing with `runtwice patches`

Give `runtwice patches` a small change that introduces a specific bug and your usual test command. It checks whether the tests pass on the original code and fail after the change. This works across languages because you supply both the patch and the test command. [Try the discount example](../examples/01-catch-a-real-bug/README.md).

## Try the built-in example

Run `runtwice patches --demo` after installation. Add `--json` for both trial reports. The demo succeeds only if the example produces its two expected results. It never evaluates your project.

## How it works

1. RunTwice creates a temporary copy of `--root`, excluding `.git` and build outputs. It links local dependency directories such as `node_modules` and `.venv` back to their original locations.
2. It sets `PYTHONDONTWRITEBYTECODE=1` and adds `-buildvcs=false` to `GOFLAGS` if the caller hasn't specified that flag.
3. It runs your optional build command and your test command on the original code. A failing baseline returns `invalid` (exit 2).
4. It applies one patch at a time, runs the commands again and restores the source file after each attempt.

## How to read the verdict

For an execution batch, RunTwice evaluates these rules in order.

| Condition | `verdict` | Exit | Next step |
| --- | --- | --- | --- |
| At least one patch leaves the tests passing | `fail` | 1 | Check the surviving change against the requirement and add a test if needed. |
| Every requested patch produces a recognized test failure | `pass` | 0 | Inspect the failing assertions to confirm they cover the intended behavior. |
| Anything else | `inconclusive` | 2 | Resolve missing evidence and rerun the affected patches. |

For example, one detected regression and one timeout yield `inconclusive`. One surviving regression and one timeout yield `fail`. An incomplete batch can expose a gap even when it cannot establish that all tests work.

Each item in `results` records an `outcome` and a short `detail` when available.

| `outcome` | What happened |
| --- | --- |
| `killed` | The command exited nonzero and its output contained a recognized test failure or assertion. |
| `survived` | The command exited zero with the change in place. |
| `compile_error` | The build command failed or the output showed a recognized compilation error. |
| `timeout` | The build or test command exceeded the time limit. |
| `unattributed` | RunTwice could not start the test command or could not identify a test failure in its nonzero exit output. |

RunTwice recognizes common failure lines from unittest, pytest, Go, Rust, GoogleTest (including typed and parameterized cases) and JavaScript runners.

- A unittest report with zero tests or a class or module fixture error stays `unattributed` even if the fixture printed `AssertionError`.
- In Node's TAP output, a failed case needs both `testCodeFailure` and an assertion marker (`ERR_ASSERTION` or `AssertionError`) in the same diagnostic block. In the spec reporter, a `✖` alone can also mean a module failed to load.

For a custom runner, preserve the failure output, including a named failure such as `FAIL: test_discount (PricingTests.test_discount)`, when that assertion actually fails. A silent nonzero exit or a runner disconnect leaves the result `unattributed`. A recognized failure can still be unrelated to the patch.

In JSON, `tested` counts attempted patches, including timeouts. The `unattributed` counter counts attempts without a recognized failure reason. RunTwice checks `--budget` before starting each patch. When time runs out, `budget_stopped` is true and `untested_ids` lists the remaining patches in input order.

## Input JSON Schema

Array or `{"patches": [...]}`:

```json
[
  {
    "id": "discount-off-by-one",
    "file": "pricing.py",
    "description": "Reject boundary equality on VIP discount threshold",
    "find": "if total >= 100:",
    "replace": "if total > 100:"
  }
]
```

`find` must match **exactly once** inside `file`.

## Usage

```sh
runtwice patches faults.json --root . --test-cmd 'pytest -q' --json
runtwice patches faults.json --root . --build-cmd 'go build ./...' --test-cmd 'go test ./...' --json
```

To validate patch files before running the tests, use `runtwice patches faults.json --root . --check --json`. A successful validation returns `checked_only: true`. It provides no evidence about test behavior.

## Patch validation and workspace boundaries

- RunTwice reports invalid patches together under `errors`. The v0.2.1 release lacks `--check` and the detailed match diagnostics below. See `runtwice patches --help` for available options.
- On `find_not_found`, `errors[].candidates` returns up to 3 exact lines from the target file (JSON-escaped tabs/spaces) with `difference` (`leading_whitespace`, `whitespace`, or `near_match`). `runtwice patches` **never** silently applies fuzzy matches.
- On `ambiguous_find` (`hits > 1`), `errors[].matched_lines` lists the 1-based line numbers of duplicates.
- RunTwice isolates source and test files using copy-on-write reflink when supported by the filesystem or real file copies (never hardlinks), while keeping dependency directories (`node_modules`, `.venv`, `venv`) symlinked.
- Pass `--test-report go-json|vitest-json|summary` with `--require-execution` (or `--min-executed N` / `--require-test NAME`) to reject silent zero-test or skipped runs on both baseline and every mutant. Custom runners can write `{"schema_version":1,"executed":N,"passed":N,"failed":N,"skipped":N}` to `$RUNTWICE_TEST_SUMMARY`.
- Every invocation receives a fresh, per-run exclusive `$RUNTWICE_CACHE_DIR`. Pass `--cargo-cache run` to point `CARGO_TARGET_DIR` inside that exclusive cache without touching the repository `target/` directory.
