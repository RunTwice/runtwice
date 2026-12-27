#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$DIR/../.." && pwd)"
run_rt() {
  if [ -n "${RUNTWICE_BIN:-}" ]; then
    "$RUNTWICE_BIN" "$@"
  else
    PYTHONPATH="$REPO_ROOT" python3 -B -m runtwice "$@"
  fi
}

echo "=== 1. Weak test (misses off-by-one at 100) ==="
set +e
report="$(run_rt patches "$DIR/faults.json" --root "$DIR" --test-cmd "python3 -B -m unittest test_weak" --json)"
rc_weak=$?
set -e
printf '%s\n' "$report"
test "$rc_weak" -eq 1
python3 -c 'import json, sys; r=json.load(sys.stdin); assert r["verdict"]=="fail" and r["survived"]==1, r' <<< "$report"

echo "=== 2. Strong test (catches off-by-one at 100) ==="
report="$(run_rt patches "$DIR/faults.json" --root "$DIR" --test-cmd "python3 -B -m unittest test_strong" --json)"
printf '%s\n' "$report"
python3 -c 'import json, sys; r=json.load(sys.stdin); assert r["verdict"]=="pass" and r["killed"]==1, r' <<< "$report"
echo "EXAMPLE_01_OK: weak test survived, strong test killed the bug"
