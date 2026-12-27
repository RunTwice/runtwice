# Targeted mutation testing with `runtwice patches`

Give `runtwice patches` a small change that introduces a specific bug and your usual test command. It checks whether the tests pass on the original code and fail after the change. This works across languages because you supply both the patch and the test command. [Try the discount example](../examples/01-catch-a-real-bug/README.md).

## How it works

1. Clones `--root` via hardlinks into a temporary directory (excluding `.git`, `node_modules`, `target`, `.venv`, etc.).
2. Automatically sets `PYTHONDONTWRITEBYTECODE=1` and `GOFLAGS=-buildvcs=false` (if not already set) so Go and Python tests work cleanly inside the `.git`-free sandbox.
3. Verifies the baseline test command passes first (otherwise returns `verdict: "invalid"`).
4. Applies each semantic fault patch one-by-one (always unlinking before writing so original inodes are never mutated) and classifies failures:
   - **`killed`**: real test assertion/runtime failure (preserves failing test name + assertion line in `detail`).
   - **`survived`**: tests stayed green even with the bug injected (`verdict: "fail"`, exit `1`).
   - **`compile_error`**: build/syntax/type error (`verdict: "inconclusive"`, exit `2`—**never falsely counted as killed**).
   - **`timeout`**: hung test killed cleanly via process group `SIGKILL`.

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

Inspect the failing assertion to verify that the intended change caused it. Also check `tested` against `total_patches` and review `timeout` and `budget_stopped` before drawing conclusions about the full batch.

## Patch validation and workspace boundaries

- On `main`, pass `--check` to validate every patch without running tests. The command reports invalid patches together under `errors`. The v0.2.1 release lacks this flag and the detailed match diagnostics below. See `runtwice patches --help` for available options.
- On `find_not_found`, `errors[].candidates` returns up to 3 exact lines from the target file (JSON-escaped tabs/spaces) with `difference` (`leading_whitespace`, `whitespace`, or `near_match`). `runtwice patches` **never** silently applies fuzzy matches.
- On `ambiguous_find` (`hits > 1`), `errors[].matched_lines` lists the 1-based line numbers of duplicates.
- **Isolation note**: Only patched target files are unlinked before writing (so original repo inodes are never mutated). Unpatched files are hardlinked for speed, so `--test-cmd` / `--build-cmd` must not mutate unpatched repo files in place.
