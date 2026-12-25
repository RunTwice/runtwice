# Verification Matrix and Execution Bridges

RunTwice separates **gap discovery** (a pure static 16-topic verification matrix (ordered `entry` -> `core` -> `systems` with S/M/L scaling) and on-demand playbooks via `guidance`), **noise-slicing execution bridges** (`run`, `compare`), and **evidence verification** (`check`, `verify`).

## 1. On-Demand Verification Matrix (`guidance`)

```sh
python3 -B -m runtwice guidance
python3 -B -m runtwice guidance fuzz
```

Displays the pure static 12-topic matrix (`compose`, `baseline`, `mutation`, `property`, `e2e`, `usability`, `fuzz`, `differential`, `invariants`, `security`, `perf`, `compat`, `interop`, `formal`, `concurrency`, `dst`) with representative open-source tools, or loads one playbook card on demand. No host-probing script is bundled: agents read the target repository directly, spot missing paradigms that fit the codebase (e.g., recommending and adding a fuzzing or DST framework), and check availability only for the specific tool they adopt.

## 3. Targeted Python AST Diff Mutation (`run mutate`)

```sh
python3 -B -m runtwice run mutate \
  --root . \
  --target pkg/logic.py \
  --lines 10-45 \
  --test-cmd "python3 -B -m unittest tests/test_logic.py" \
  --budget 30 \
  --json
```

- Runs entirely inside an isolated temporary copy of `--root`; never modifies your working tree.
- Confirms baseline `--test-cmd` passes first (`invalid` otherwise).
- Mutates comparison operators, boolean ops, arithmetic `+`/`-`, and boolean/small-integer boundaries within `--lines`.
- Returns `pass` (exit 0) if all tested mutants are killed, `fail` (exit 1) with up to 5 concrete survived mutants, or `inconclusive` (exit 2) if no candidate mutants exist or budget expires before testing.

## 4. Paired Anti-Noise Latency Comparison (`compare`)

```sh
python3 -B -m runtwice compare \
  --before "python3 old.py" \
  --after "python3 new.py" \
  --rounds 12 --warmup 2 --budget-pct 10 --json
```

Also supports directory pairs (`--before dirA --after dirB --cmd "..."`) and prepared pairs (`--pair PAIR_DIR --cmd "..."`).

- Randomizes `AB` vs `BA` order on every round with a recorded seed to cancel monotonic drift.
- Computes a paired 95% bootstrap confidence interval `[L, U]` against `--budget-pct B`:
  - `L > B` -> `regression` (exit 1)
  - `U <= B` -> `within_budget` (exit 0)
  - `L <= B < U` (or fewer than 6 rounds, or fewer than 20 rounds for `p95`) -> `inconclusive` (exit 2)

## 5. Go Native Fuzzing Bridge (`run go-fuzz`)

```sh
python3 -B -m runtwice run go-fuzz FuzzParse --cwd . --package . --budget 10 --json
```

Strips repetitive `fuzz: elapsed:` lines, reads any newly written `testdata/fuzz/<target>/<id>` failing corpus entry, and prints the exact deterministic replay command (`go test -run=FuzzParse/<id>`). Distinguishes `fail`, `no_violation_found`, `inconclusive` (unmatched target / 0 executions), and `invalid` (build/setup failure).

## 6. Python Hypothesis Bridge (`run hypothesis`)

```sh
python3 -B -m runtwice run hypothesis tests/test_props.py --budget 30 --json
```

Supports `--python /path/to/venv/bin/python` or opt-in `--uv`. Tracks actual `@given` example executions so a file that exits 0 without running any property checks returns `inconclusive`, and slices failing output down to the `Falsifying example:` block.

## 7. Skill Setup (`setup`)

```sh
python3 -B -m runtwice setup --client project --dry-run
python3 -B -m runtwice setup --client project
python3 -B -m runtwice setup --client project --check
```

Installs or checks the thin `SKILL.md` in `.agents/skills/runtwice/SKILL.md` (default `--client project`), `--client codex|claude|gemini`, or `--target-dir <DIR>`.

## Boundary for Heavy Engines

Heavyweight C++/system submodule DST harnesses and OS-level hardware-breakpoint race amplifiers belong in dedicated standalone engine repositories and are linked from `guidance dst` rather than bundled into this pure-stdlib aggregation package.

## 8. Project-Tailored Blueprints (`blueprint`)

```sh
python3 -B -m runtwice blueprint validate .runtwice/blueprint.json --json
python3 -B -m runtwice blueprint run .runtwice/blueprint.json --json
python3 -B -m runtwice blueprint run .runtwice/blueprint.json --only <check-id>
```

A blueprint (schema `1`) records a repository's `intent`, `leverage_points`, external `oss_recommendations` (for ecosystem tools you search/install separately rather than bundling), and 2-3 fast `checks` mixing `"runtwice"`, `"project_native"`, and `"oss_tool"` commands under strict `budget_seconds`.

## 9. Cross-Language Semantic Fault Sandbox (`run patches`)

```sh
python3 -B -m runtwice run patches faults.json --root . --test-cmd "go test ./..." --json
```

Accepts a JSON list (or `{"patches": [...]}`) of `{"id", "file", "description", "find", "replace"}` entries via file or stdin (`-`). Validates that every `find` matches **exactly once** in its target file, clones `--root` via instant inode-safe hardlinks (never modifying the working tree), verifies baseline `--test-cmd` passes, and tests each semantic fault under timeout. Works identically across Go, Python, Rust, TypeScript, C++, SQL, and config files with zero language-parser maintenance.
