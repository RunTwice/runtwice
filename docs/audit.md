# Anti-False-Green Receipt Audit (`runtwice audit`)

Native open-source DST engines excel at running deterministic simulations (`subsim` for C++, `turmoil`/`madsim` for Rust, `testing/synctest` for Go, `OpenDST`/`Tickloom`/`Fray` for Java, `detloop` for Python, `Chronos`/`Determined` for TypeScript). `runtwice audit` adds one zero-dependency gate to reject hollow passes, verify determinism, and prevent cheating replays.

## Unified `receipt.json` Schema

100% compatible with [`RunTwice/subsim`](https://github.com/RunTwice/subsim):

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

Required non-negative integers (booleans like `true` rejected): `executed_seeds`, `sut_calls`, `oracle_checks`. Duplicate JSON keys and non-finite numbers (`NaN`, `Infinity`) are rejected.

## Three Modes (mutually exclusive)

### 1. Offline receipt audit

```sh
runtwice audit receipt.json --min-seeds 100 --require-faults --require-fault-site net.drop --json
```

### 2. Run any language's DST command + determinism check

Deletes any stale receipt before spawning, sets `RUNTWICE_DST_RECEIPT` and `PYTHONDONTWRITEBYTECODE=1`, SHA-256 seals `--sut` and `--driver` files, optionally runs twice to verify identical `sample_trace_hashes` (`--determinism-check`), and saves `failure_bundle.json` on failure:

```sh
runtwice audit \
  --run 'go test ./wal -run TestWAL_DST -count=1' \
  --replay-cmd 'DST_SEED={seed} go test ./wal -run TestWAL_DST -count=1' \
  --sut wal/ --driver wal/dst_test.go \
  --min-seeds 100 --require-faults --determinism-check \
  --bundle-out .runtwice/wal_failure.json --json
```

### 3. Replay a sealed failure bundle (with anti-cheating gate)

```sh
runtwice audit --replay .runtwice/wal_failure.json --json
```

- Unchanged files + same failure hash → `REPRODUCED_VERIFIED` (`exit 0`)
- Unchanged files + different failure hash → `TRACE_HASH_MISMATCH` (`exit 1`)
- Unchanged files + exits `0` → `NOT_REPRODUCED_NONDETERMINISTIC` (`exit 1`)
- Changed files + exits `0` without valid receipt (`sut_calls > 0`, `oracle_checks > 0`) → `FALSE_GREEN_REJECTED` (`exit 2`)
- Changed files + exits `0` with verified receipt → `NOT_REPRODUCED_AFTER_CHANGE` (`exit 0`)

See [`examples/02-reject-a-false-green/`](../examples/02-reject-a-false-green/) for a runnable demo.
