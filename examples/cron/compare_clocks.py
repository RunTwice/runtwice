"""Check callback lateness on the same binaries with virtual and optional real time."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import json
from pathlib import Path
import re
from statistics import median
import subprocess
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from runtwice.gotest import offline_env, test_binary


def run(program, real):
    # Old module versions opt into legacy timer channels. Use modern timers on both sides.
    env = dict(offline_env(), REAL_CLOCK="yes" if real else "", GODEBUG="asynctimerchan=0")
    limit = 660 if real else 8
    proc = subprocess.run([str(program), "-test.run", "^TestClockParity$",
                           "-test.v", f"-test.timeout={limit}s"], env=env,
                          cwd=program.parent, capture_output=True, text=True, timeout=limit + 2)
    if proc.returncode:
        raise RuntimeError((proc.stderr or proc.stdout)[-400:])
    data = dict(re.findall(r"\b(planned|removed|observed|lag) (-?[0-9.]+) seconds", proc.stdout))
    if len(data) != 4:
        raise ValueError("incomplete observations")
    return {k: float(v) for k, v in data.items()}


def check(r, original, tolerance):
    expected_lag = 270 if original else 0
    # Every rounds to a whole second, so compare to the public scheduled instant.
    return (359 <= r["planned"] <= 360 and 270 <= r["removed"] <= 270 + tolerance
            and abs(r["lag"] - expected_lag) <= tolerance
            and abs(r["observed"] - r["planned"] - r["lag"]) < 0.003)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--before", type=Path, required=True)
    p.add_argument("--after", type=Path, required=True)
    p.add_argument("--wall", action="store_true",
                   help="also spend approximately 10 minutes and 30 seconds using real timers")
    args = p.parse_args()
    report = {}
    with ExitStack() as stack, ThreadPoolExecutor(max_workers=2) as pool:
        start = perf_counter()
        programs = [stack.enter_context(test_binary(path, HERE / "driver.parity.go"))
                    for path in (args.before, args.after)]
        report["build_seconds"] = perf_counter() - start
        for real in ([False, True] if args.wall else [False]):
            elapsed = []
            for _ in range(1 if real else 5):
                start = perf_counter()
                pair = list(pool.map(lambda p: run(p, real), programs))
                elapsed.append(perf_counter() - start)
                if not all(check(row, index == 0, 2 if real else 0) for index, row in enumerate(pair)):
                    raise RuntimeError(f"unexpected scheduling evidence: {pair}")
            report["wall" if real else "virtual"] = dict(pair=pair, seconds=median(elapsed))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
