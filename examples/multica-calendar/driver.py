"""Run the three calendar probes in a single offline Go test."""

import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile


MODULE = """module example.invalid/calendar

go 1.26.3

require github.com/robfig/cron/v3 v3.0.1
replace github.com/robfig/cron/v3 => ./cronlib
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--subject", type=Path, required=True)
    subject = parser.parse_args().subject.resolve()
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory).resolve()
        (root / "tmp").mkdir()
        (root / "go.mod").write_text(MODULE, encoding="utf-8")
        source = subject / "server/internal/service/cron.go"
        if not source.is_file():
            source = subject / "cron.go"
        if not source.is_file() or not (subject / "cronlib/go.mod").is_file():
            raise ValueError("need the exported calendar module and cronlib dependency")
        (root / "cron.go").symlink_to(source)
        (root / "cronlib").symlink_to(subject / "cronlib", target_is_directory=True)
        (root / "calendar_test.go").symlink_to(Path(__file__).with_name("driver.test.go"))
        (root / "inputs.json").write_bytes(sys.stdin.buffer.read())
        env = dict(os.environ, GOENV="off", GOFLAGS="", GOWORK="off",
                   GOTOOLCHAIN="local", GOPROXY="off", GOSUMDB="off",
                   GOTELEMETRY="off", CGO_ENABLED="0", GOMAXPROCS="1",
                   GOPATH=str(root / "gopath"), GOCACHE=os.environ.get("GOCACHE", str(root / "cache")),
                   HOME=str(root), TMPDIR=str(root / "tmp"), TZ="UTC")
        subprocess.run(
            ["go", "test", "-count=1", "-p=1", "-vet=off", "-timeout=3s", "."],
            cwd=root, env=env, stdout=sys.stderr, check=True, timeout=28,
        )
        sys.stdout.buffer.write((root / "results.json").read_bytes())


if __name__ == "__main__":
    main()
