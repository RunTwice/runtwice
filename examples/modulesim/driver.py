"""Build one reservation replay program and run each timeline in a fresh process."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

SOURCE = Path(__file__).resolve().with_suffix(".cpp")


def commands(inputs):
    if not isinstance(inputs, dict) or set(inputs) != {"operations"}:
        raise ValueError("expected operations")
    operations = inputs["operations"]
    if not isinstance(operations, list) or not operations:
        raise ValueError("missing operations")
    for row in operations:
        if row == ["sample"]:
            continue
        if not (isinstance(row, list) and len(row) == 2
                and row[0] in ("reserve", "advance", "renew", "fire", "drop")
                and type(row[1]) is int and 0 < row[1] <= 2147483647):
            raise ValueError(f"invalid operation {row!r}")
    return "".join(" ".join(map(str, row)) + "\n" for row in operations)


def observations(trace):
    """Identify timers by the deadlines actually armed by the component."""
    timers = {}
    events = []
    samples = {}
    for line in trace.splitlines():
        tick, action, raw = line.split()
        now, value = int(tick), int(raw)
        if action == "advanced":
            continue
        if action == "armed":
            if len(timers) >= 2 or value in timers:
                raise ValueError("expected one reservation and at most one extension")
            timers[value] = "renewal" if timers else "initial"
            events.append(f"{timers[value]}_timer_armed")
        elif action in ("fired", "dropped"):
            events.append(f"{timers[value]}_timer_{action}")
        elif action == "renewed":
            initial = next(iter(timers))
            if now < initial and value > initial and timers.get(value) == "renewal":
                events.append("renewed_before_expiry")
            else:
                events.append("renewed")
        elif action in ("reserved", "rejected"):
            events.append(action)
        elif action == "active":
            if raw not in ("0", "1") or tick in samples:
                raise ValueError(f"invalid sample {line!r}")
            samples[tick] = bool(value)
            for deadline, role in timers.items():
                if now in (deadline - 1, deadline):
                    when = "at" if now == deadline else "before"
                    expiry = "initial" if role == "initial" else "renewed"
                    events.append(f"sample_{when}_{expiry}_expiry")
        else:
            raise ValueError(f"unknown observation {line!r}")
    if not samples or not events:
        raise ValueError("missing observations")
    return {"events": events, "observed": samples}


def run_batch(subject, batch):
    if not isinstance(batch, dict) or set(batch) != {"target", "control", "missed"}:
        raise ValueError("expected three cases")
    scripts = {key: commands(inputs) for key, inputs in batch.items()}
    if not (subject / "reservation.hpp").is_file():
        raise ValueError("missing reservation.hpp")
    with tempfile.TemporaryDirectory() as directory:
        binary = Path(directory) / "replay"
        subprocess.run(["g++", "-std=c++17", "-Wall", "-Wextra", "-I", subject,
                        SOURCE, "-o", binary], check=True, stdout=sys.stderr, timeout=18)
        results = {}
        for key, script in scripts.items():
            result = subprocess.run([binary], input=script, text=True,
                                    stdout=subprocess.PIPE, check=True, timeout=3)
            results[key] = observations(result.stdout)
        return results


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--subject", required=True, type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(run_batch(args.subject, json.load(sys.stdin.buffer))))
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        sys.exit(f"modulesim: {exc}")


if __name__ == "__main__":
    main()
