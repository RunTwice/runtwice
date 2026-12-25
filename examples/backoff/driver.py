"""Expose the same retry experiment through virtual Go time or an opt-in real timer."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from runtwice.gotest import offline_env, test_binary


def run(executable, batch, *, wall=False):
    if wall and set(batch) != {"target"}:
        raise ValueError("wall-clock check is target-only")
    for params in batch.values():
        if set(params) != {"work_ms", "notify_ms", "delay_ms"} or not all(
                type(x) is int and 0 <= x <= 900000 for x in params.values()):
            raise ValueError("expected bounded integer durations in milliseconds")
    env = offline_env()
    env.update(RT_CASES=json.dumps(batch), RT_WALL="explicit" if wall else "")
    timeout = 940 if wall else 4
    proc = subprocess.run([str(executable), "-test.run", "^TestBudgetExperiment$",
                           "-test.v", f"-test.timeout={timeout}s"], cwd=executable.parent,
                          env=env, capture_output=True, text=True, timeout=timeout + 1)
    if proc.returncode != 0:
        raise RuntimeError((proc.stderr or proc.stdout)[-400:])
    result, = [json.loads(line[7:]) for line in proc.stdout.splitlines()
               if line.startswith("RESULT ")]
    if result.keys() != batch.keys():
        raise ValueError("incomplete Go result")
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--subject", required=True, type=Path)
    args = parser.parse_args()
    batch = json.load(sys.stdin)
    if set(batch) != {"target", "control", "missed"}:
        parser.error("expected three cases")
    with test_binary(args.subject, HERE / "driver.go") as exe:
        print(json.dumps(run(exe, batch)))


if __name__ == "__main__":
    main()
