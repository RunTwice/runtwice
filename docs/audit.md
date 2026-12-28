# Anti-False-Green Receipt Audit (`runtwice audit`)

A simulation can report 200 passing seeds even if it never checked a result. `runtwice audit` reads the runner's JSON report (a *receipt*) and checks whether it recorded real calls, independent comparisons and any faults you required. [Try the two sample receipts](../examples/02-reject-a-false-green/README.md).

## Unified `receipt.json` Schema

The following example shows a language-agnostic JSON receipt schema that any deterministic simulation testing (DST) or fault-injection runner can emit. `runtwice audit` verifies schema and counter consistency only—it does not independently prove that the system under test executed or that the oracle checked the right business contract.

```json
{
  "schema_version": 1,
  "language": "go",
  "engine": "testing/synctest",
  "executed_seeds": 200,
  "passed_seeds": 200,
  "failed_seeds": 0,
  "sut_calls": 1800,
  "oracle_checks": 900,
  "total_fault_checks": 400,
  "total_faults": 42,
  "fault_sites": {"disk.pwrite": 12, "net.drop": 30},
  "sample_trace_hashes": {"1": "0x9e3779b97f4a7c15"},
  "first_failing_seed": null,
  "failure_reason": null,
  "failure_trace_hash": null
}
```

The required fields are `executed_seeds`, `sut_calls` and `oracle_checks`. Each must be a non-negative integer. A passing run needs at least one execution of the system under test, one independent check and at least `--min-seeds` executed seeds (default 1). If both pass and failure counts are present, their sum must match `executed_seeds`. JSON booleans in integer fields, duplicate keys and non-finite numbers are invalid.

- `--require-faults` requires a positive `total_faults`.
- Repeat `--require-fault-site NAME` to require a positive count for each named site in `fault_sites`.
- `--require-trace-hash` requires a nonblank hash in `sample_trace_hashes` with a nonblank seed ID, or a nonblank `failure_trace_hash`. It works offline and with `--run`. On its own it runs no comparison.
- If present, `failure_trace_hash` must be a string or `null`, even when the receipt also supplies valid samples. Blank strings and `null` provide no trace evidence.

The runner supplies the counts and hashes. The auditor cannot establish that an assertion expresses the right business rule or that a reported event actually occurred.

## Three Modes (mutually exclusive)

Use `--determinism-check` only with `--run`. Replay takes its requirements from the saved bundle. Run a separate offline audit if you need to apply additional requirements.

### 1. Offline receipt audit

```sh
runtwice audit receipt.json --min-seeds 100 --require-faults --require-fault-site net.drop --json
```

### 2. Run any language's DST command + determinism check

The driver must write its receipt to the path in `RUNTWICE_DST_RECEIPT` or the `{receipt}` placeholder. RunTwice removes stale receipts before each command, sets `PYTHONDONTWRITEBYTECODE=1` and records SHA-256 digests for files under `--sut` and `--driver`. If the first command exits nonzero, `--bundle-out` saves a failure bundle.

Use distinct file paths for `--receipt` and `--bundle-out`. A directory in place of a file, a failure to prepare the receipt or a failure to write the bundle returns `invalid` (exit 2). For both `--run` and `--replay`, set `--timeout` to a positive, finite number of seconds per command (default 120).

```sh
runtwice audit \
  --run 'go test ./wal -run TestWAL_DST -count=1' \
  --replay-cmd 'DST_SEED={seed} go test ./wal -run TestWAL_DST -count=1' \
  --sut wal/ --driver wal/dst_test.go \
  --min-seeds 100 --require-faults --determinism-check \
  --bundle-out .runtwice/wal_failure.json --json
```

#### What does a passing determinism check mean?

`--determinism-check` runs the command a second time only after the first run passes. **Both receipts must independently pass the same checks.** This includes the seed minimum, calls, comparisons, requested fault counts and sites, and a trace hash in each run. Only then does RunTwice compare all recorded sample IDs and hashes, plus any failure trace hash. Matching samples cover only the traces the runner recorded.

For example, if the second run records `oracle_checks: 0` and repeats the first hash, the result is `false_green_rejected`. Inspect `failed_run: 2` and `gate_errors`. The first receipt remains available in `receipt` and at the path you supplied to `--receipt`. The JSON fields `audit` and `second_audit` hold the individual audit results when available. Each includes its receipt.

| Outcome during a determinism check | Verdict | CLI exit |
| --- | --- | --- |
| Both audits pass and recorded traces match | `pass` | 0 |
| A receipt reports a simulation failure | `fail` | 1 |
| A receipt fails a required check, including a missing trace | `false_green_rejected` | 2 |
| A parsed receipt has invalid fields | `invalid` | 2 |
| Two passing receipts have different traces | `nondeterministic` with `hash_diffs` | 1 |
| The second command times out, exits nonzero or produces no readable receipt | `nondeterministic` | 1 |

`determinism_verified` is true only for the first row. On failure, `failed_run` identifies the run where the check stopped, including run 2 for a trace mismatch. If the first command times out the result is `inconclusive` (exit 2). A nonzero first exit gives `fail` (exit 1). A zero first exit without a readable receipt gives `false_green_rejected` (exit 2).

### 3. Replay a sealed failure bundle (with anti-cheating gate)

```sh
runtwice audit --replay .runtwice/wal_failure.json --json
```

- Unchanged files + same failure hash → `REPRODUCED_VERIFIED` (`exit 0`)
- Unchanged files + different failure hash → `TRACE_HASH_MISMATCH` (`exit 1`)
- Unchanged files + exits `0` → `NOT_REPRODUCED_NONDETERMINISTIC` (`exit 1`)
- Changed files + exits `0` without valid receipt (`sut_calls > 0`, `oracle_checks > 0`) → `FALSE_GREEN_REJECTED` (`exit 2`)
- Changed files + exits `0` with verified receipt → `NOT_REPRODUCED_AFTER_CHANGE` (`exit 0`)

Check the reported seed, any input drift and the failing assertion. A comparison of failure hashes is possible only when both runs supply them.
