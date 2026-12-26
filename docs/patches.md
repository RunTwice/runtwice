# Semantic Fault Sandbox (`runtwice patches`)

`runtwice patches` proves that a green test suite actually catches real bugs—in **any language** (Python, Go, Rust, TypeScript, C++, SQL)—without modifying your working tree.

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

See [`examples/01-catch-a-real-bug/`](../examples/01-catch-a-real-bug/) for a runnable demo.

## Validation & Workspace Boundary Notes

- Pass `--check` to batch-validate every patch upfront without running tests. All invalid patches are returned together under `errors`.
- On `find_not_found`, `errors[].candidates` returns up to 3 exact lines from the target file (JSON-escaped tabs/spaces) with `difference` (`leading_whitespace`, `whitespace`, or `near_match`). `runtwice patches` **never** silently applies fuzzy matches.
- On `ambiguous_find` (`hits > 1`), `errors[].matched_lines` lists the 1-based line numbers of duplicates.
- **Isolation note**: Only patched target files are unlinked before writing (so original repo inodes are never mutated). Unpatched files are hardlinked for speed, so `--test-cmd` / `--build-cmd` must not mutate unpatched repo files in place.
