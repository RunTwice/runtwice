"""Build one offline Go test batch in an isolated copy of the production package."""

import argparse
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--subject", type=Path, required=True)
    subject = parser.parse_args().subject
    inputs = json.load(sys.stdin)
    if set(inputs) != {"target", "control", "missed"}:
        raise ValueError("expected three probes")
    for probe in inputs.values():
        minute = probe["remove_minute"]
        if minute is not None and (type(minute) is not int or minute not in (0, 45)):
            raise ValueError("unsupported removal time")

    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        for source in subject.glob("*.go"):
            if not source.name.endswith("_test.go"):
                shutil.copyfile(source, root / source.name)
        shutil.copyfile(Path(__file__).with_suffix(".go"), root / "probe_test.go")
        (root / "go.mod").write_text("module github.com/robfig/cron/v3\n\ngo 1.26\n")
        (root / "inputs.json").write_text(json.dumps(inputs), encoding="utf-8")
        env = dict(os.environ, GOENV="off", GOFLAGS="", GOWORK="off", GOPROXY="off",
                   GOSUMDB="off", GOTOOLCHAIN="local", GOTELEMETRY="off",
                   GOMAXPROCS="1", CGO_ENABLED="0", GOTMPDIR=directory, TZ="UTC")
        env.setdefault("GOCACHE", str(root / "cache"))
        command = ["go", "test", "-count=1", "-vet=off", "-p=1", "-timeout=4s", "."]
        with subprocess.Popen(command, cwd=root, env=env, stdout=sys.stderr,
                              start_new_session=True) as process:
            try:
                status = process.wait(timeout=28)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                raise
            if status:
                raise SystemExit(status)
        sys.stdout.buffer.write((root / "results.json").read_bytes())


if __name__ == "__main__":
    main()
