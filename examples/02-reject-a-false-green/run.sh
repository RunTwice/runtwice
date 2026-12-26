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
run_rt audit "$DIR/false_green_receipt.json" --min-seeds 100 --require-faults --json > /tmp/rt_ex02_bad.json
rc_bad=$?
set -e
cat /tmp/rt_ex02_bad.json
test "$rc_bad" -eq 2
python3 -c 'import json; r=json.load(open("/tmp/rt_ex02_bad.json")); assert r["verdict"]=="false_green_rejected", r'

echo "=== 2. Valid receipt (verified seeds, SUT calls, oracle checks, faults) ==="
run_rt audit "$DIR/valid_receipt.json" --min-seeds 100 --require-faults --require-fault-site net.drop --json > /tmp/rt_ex02_ok.json
cat /tmp/rt_ex02_ok.json
python3 -c 'import json; r=json.load(open("/tmp/rt_ex02_ok.json")); assert r["verdict"]=="pass", r'
rm -f /tmp/rt_ex02_bad.json /tmp/rt_ex02_ok.json
echo "EXAMPLE_02_OK: false green rejected (exit 2), valid receipt passed (exit 0)"
