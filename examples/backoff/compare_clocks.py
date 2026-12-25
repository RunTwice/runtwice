"""Time the same target on two prebuilt programs. Real timers require explicit opt-in."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import json
from pathlib import Path
from statistics import median
from time import perf_counter

from driver import HERE, run, test_binary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", required=True, type=Path)
    parser.add_argument("--after", required=True, type=Path)
    parser.add_argument("--wall", action="store_true",
                        help="also spend about 15 minutes waiting for the real timers")
    opts = parser.parse_args()
    spec = json.loads((HERE / "experiment.json").read_text())["cases"]["target"]
    batch = {"target": spec["input"]}
    results = {}
    with ExitStack() as stack, ThreadPoolExecutor(max_workers=2) as pool:
        start = perf_counter()
        programs = [stack.enter_context(test_binary(src, HERE / "driver.go"))
                    for src in (opts.before, opts.after)]
        results["build_seconds"] = perf_counter() - start
        for wall in ([False, True] if opts.wall else [False]):
            seconds = []
            for _ in range(1 if wall else 5):
                start = perf_counter()
                pair = list(pool.map(lambda exe: run(exe, batch, wall=wall), programs))
                seconds.append(perf_counter() - start)
                for row, key in zip(pair, ("failure", "expected")):
                    record = row["target"]
                    seen = iter(record["events"])
                    if record["observed"] != spec[key] or not all(
                            event in seen for event in spec["required_order"]):
                        raise RuntimeError(f"unexpected case evidence: {row}")
                if "records" in results and results["records"] != pair:
                    raise RuntimeError("observations or event order changed")
                results["records"] = pair
            results["wall_seconds" if wall else "virtual_seconds"] = median(seconds)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
