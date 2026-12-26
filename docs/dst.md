# Cross-Language DST Anti-False-Green Gate (`runtwice dst`)

Native open-source DST engines already excel at running deterministic simulations per language (`subsim` for C++, `turmoil`/`madsim` for Rust, `testing/synctest` for Go, `OpenDST`/`Tickloom`/`Fray` for Java, `detloop` for Python, `Chronos`/`Determined` for TypeScript). Most of them **do not enforce anti-false-green auditing, determinism re-checks, or SHA-256 replay gating against coding agents**.

`runtwice dst` fills that exact gap with one zero-dependency Python 3.10+ gate.

## Unified `receipt.json` Contract

100% backward-compatible with [`RunTwice/subsim`](https://github.com/RunTwice/subsim)'s `receipt.json`:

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
  "fault_sites": {
    "disk.pwrite": 12,
    "net.drop": 30
  },
  "sample_trace_hashes": {
    "1": "0x9e3779b97f4a7c15",
    "2": "0xbf58476d1ce4e5b9"
  },
  "first_failing_seed": null,
  "failure_reason": null,
  "failure_trace_hash": null,
  "shrunk_ops": [],
  "modeled_boundaries": ["atomic_fsync", "network_partition"]
}
```

Required integer fields (booleans like `true` are rejected): `executed_seeds`, `sut_calls`, `oracle_checks`. Duplicate JSON keys and non-finite numbers (`NaN`, `Infinity`) are rejected.

## Commands & Exit Codes

| Exit Code | Verdicts | Meaning |
| --- | --- | --- |
| `0` | `pass`, `reproduced`, `reproduced_drifted`, `fixed` | Gate passed, failure reproduced cleanly, or verified fixed after real edits |
| `1` | `fail`, `nondeterministic` | Real bug caught, trace hash mismatch across identical runs, or flaky replay |
| `2` | `false_green_rejected`, `invalid`, `inconclusive` | Zero SUT/oracle/faults, stale/missing receipt, cheating replay, bad schema, or timeout |

### 1. Audit an existing receipt (any language or `subsim`)

```sh
runtwice dst audit receipt.json \
  --min-seeds 100 \
  --require-faults \
  --require-fault-site net.drop \
  --require-trace-hash \
  --json
```

### 2. Run any language's DST driver with anti-false-green + determinism check

`runtwice dst run` deletes any stale receipt before spawning, sets `RUNTWICE_DST_RECEIPT` (and expands `{receipt}` in `--cmd`), SHA-256 seals all `--sut` and `--driver` files, optionally runs twice to assert identical `sample_trace_hashes` (`--determinism-check`), and writes `failure_bundle.json` on failure:

```sh
runtwice dst run \
  --cmd 'go test ./wal -run TestWAL_DST -count=1' \
  --replay-cmd 'DST_SEED={seed} go test ./wal -run TestWAL_DST -count=1' \
  --sut wal/ \
  --driver wal/dst_test.go \
  --min-seeds 100 \
  --require-faults \
  --determinism-check \
  --bundle-out .runtwice/wal_failure.json \
  --json
```

### 3. Replay a sealed failure bundle (with anti-cheating gate)

```sh
runtwice dst replay --bundle .runtwice/wal_failure.json --json
```

- Unchanged files + same failure hash → `REPRODUCED_VERIFIED` (`exit 0`)
- Unchanged files + different failure hash → `TRACE_HASH_MISMATCH` (`exit 1`)
- Unchanged files + suddenly exits `0` → `NOT_REPRODUCED_NONDETERMINISTIC` (`exit 1`)
- Changed files + exits `0` **without valid receipt (`sut_calls > 0`, `oracle_checks > 0`)** → `FALSE_GREEN_REJECTED` (`exit 2`)
- Changed files + exits `0` with verified receipt → `NOT_REPRODUCED_AFTER_CHANGE` (`exit 0`)

## Emitting `receipt.json` from Your Language (Minimal Pattern)

Simply write JSON to `os.Getenv("RUNTWICE_DST_RECEIPT")` / `System.getenv("RUNTWICE_DST_RECEIPT")` / `std::env::var("RUNTWICE_DST_RECEIPT")` / `os.environ["RUNTWICE_DST_RECEIPT"]` / `process.env.RUNTWICE_DST_RECEIPT` at the end of your DST test:

- **Go (`testing/synctest`)**: increment `sutCalls`, `oracleChecks`, `faultSites[site]` atomically inside the bubble and `json.Marshal` to `RUNTWICE_DST_RECEIPT`.
- **Rust (`turmoil` / `madsim`)**: track counts across simulated hosts and serialize via `serde_json` to `RUNTWICE_DST_RECEIPT`.
- **Java (`OpenDST` / `Tickloom`)**: write counters + per-seed state hashes from JUnit `@AfterAll` to `RUNTWICE_DST_RECEIPT`.
- **Python (`detloop`)**: dump receipt JSON at the end of the `asyncio` simulation loop.
- **TypeScript (`Chronos` / `Determined`)**: `fs.writeFileSync(process.env.RUNTWICE_DST_RECEIPT!, JSON.stringify(receipt))`.
- **C++17 (`RunTwice/subsim`)**: built in — `SuiteRunner` emits compatible `receipt.json` out of the box.
