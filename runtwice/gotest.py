"""Build a single-package, standard-library Go test once in an isolated workdir."""
from contextlib import contextmanager
from pathlib import Path
import os
import shutil
import subprocess
import tempfile


def offline_env():
    return dict(os.environ, GOENV="off", GOFLAGS="", GOWORK="off", GOPROXY="off",
                GOSUMDB="off", GOTOOLCHAIN="local", GOTELEMETRY="off",
                GOMAXPROCS="2", TZ="UTC")


@contextmanager
def test_binary(subject, driver):
    """Reuse the original go.mod and production sources of a local Go package."""
    subject = Path(subject)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        sources = [f for f in sorted(subject.glob("*.go"))
                   if not f.name.endswith("_test.go")]
        if not sources:
            raise ValueError("no Go production files")
        for src in [*sources, subject / "go.mod"]:
            if src.is_symlink() or not src.is_file():
                raise ValueError(f"expected a plain file: {src.name}")
            shutil.copyfile(src, root / src.name)
        shutil.copyfile(driver, root / "driver_test.go")
        executable = root / "experiment.test"
        subprocess.run(
            ["go", "test", "-p=1", "-vet=off", "-mod=readonly", "-c",
             "-o", str(executable), "."], cwd=root, env=offline_env(),
            stdout=subprocess.DEVNULL, timeout=22, check=True)
        yield executable
