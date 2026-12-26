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
run_rt patches "$DIR/faults.json" --root "$DIR" --test-cmd "python3 -B -m unittest test_weak" --json > /tmp/rt_ex01_weak.json
rc_weak=$?
set -e
cat /tmp/rt_ex01_weak.json
test "$rc_weak" -eq 1
python3 -c 'import json; r=json.load(open("/tmp/rt_ex01_weak.json")); assert r["verdict"]=="fail" and r["survived"]==1, r'

echo "=== 2. Strong test (catches off-by-one at 100) ==="
run_rt patches "$DIR/faults.json" --root "$DIR" --test-cmd "python3 -B -m unittest test_strong" --json > /tmp/rt_ex01_strong.json
cat /tmp/rt_ex01_strong.json
python3 -c 'import json; r=json.load(open("/tmp/rt_ex01_strong.json")); assert r["verdict"]=="pass" and r["killed"]==1, r'
rm -f /tmp/rt_ex01_weak.json /tmp/rt_ex01_strong.json
echo "EXAMPLE_01_OK: weak test survived, strong test killed the bug"
