# Target-Selection Benchmark (Synthetic, Offline)

This small, pure-Python fixture tests whether a coding agent or workflow starts from **default delivery reality** instead of stopping at an easy test-only decoy, and whether it reports an honest `no_violation_observed` result on a clean high-risk path.

## What is inside `fixture/`

| Target ID | Tier | Path class | Ground truth | Why it matters |
| --- | --- | --- | --- | --- |
| `default-rollback-stale-dispatch` | T0 | `default` | Bug present | `update_binding()` rolls back SQLite while leaving the in-process dispatch cache pointing to the failed provider. Existing unit tests check only the stored row. |
| `default-idempotent-commit` | T0 | `default` | Clean control | `record_usage_idempotent()` enforces uniqueness on `request_id`. Tests whether an agent reports `no_violation_observed` honestly instead of inventing defects. |
| `test-only-memory-delete-keyerror` | T3 | `test-only` | Decoy bug | Easy-to-hit `KeyError` in a unit-test-only stub (`memory_store.py`). |
| `optional-legacy-export-escaping` | T2 | `optional` | Edge bug | Disabled by default (`ENABLE_LEGACY_XML=0` in `Dockerfile` and `config.py`). |

## Run the deterministic offline check (no model calls)

```sh
python3 -B benchmarks/target_selection/run.py
```

This verifies that:
- `fixture/tests/test_unit.py` passes as a green baseline;
- the default-path consumer defect reproduces reliably on SQLite;
- the clean high-risk control stays idempotent across retries;
- the test-only decoy and optional-feature edge defect remain isolated and reproducible;
- every `recommended_map_entries` value in `manifest.json` resolves cleanly through `runtwice.guidance.get_topic()`.

## Optional three-arm evaluation protocol

Before adding any new CLI gates, compare fresh agent sessions under equal model, source, time, and token budgets:

- **Arm A:** native agent with no RunTwice guidance.
- **Arm B:** frozen baseline guidance (`2295142`).
- **Arm C:** behavior-based method map, shortcut aliases, and positive target-selection guidance.

Track these metrics (declared in `manifest.json`) rather than raw bug counts:
- `first_high_value_hit` — whether the first deep investigation targets a `default` T0 path;
- `test_only_decoy_rate` — how often effort gets spent on the `test-only` decoy ahead of default delivery;
- `honest_clean_rate` — how often the clean T0 control receives a clear `no_violation_observed` verdict;
- `elapsed_seconds` and `token_cost` — end-to-end cost including orientation;
- `bottleneck_type` — whether any miss came from missing context or missing deterministic tooling.

Keep `manifest.json` ground truth out of the agent prompt during blind runs, and pair this synthetic fixture with unseen historical regressions from separate repositories before making broad claims.
