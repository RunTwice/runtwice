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

echo "=== 1. False-green receipt (oracle_checks=0, total_faults=0) ==="
set +e
report="$(run_rt audit "$DIR/false_green_receipt.json" --min-seeds 100 --require-faults --json)"
rc_bad=$?
set -e
printf '%s\n' "$report"
test "$rc_bad" -eq 2
python3 -c 'import json, sys; r=json.load(sys.stdin); assert r["verdict"]=="false_green_rejected", r' <<< "$report"

echo "=== 2. Valid receipt (verified seeds, SUT calls, oracle checks, faults) ==="
report="$(run_rt audit "$DIR/valid_receipt.json" --min-seeds 100 --require-faults --require-fault-site net.drop --json)"
printf '%s\n' "$report"
python3 -c 'import json, sys; r=json.load(sys.stdin); assert r["verdict"]=="pass", r' <<< "$report"
echo "EXAMPLE_02_OK: false green rejected (exit 2), valid receipt passed (exit 0)"
