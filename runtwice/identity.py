"""Content identities for small, trusted, stationary local trees."""

import hashlib
import os
from pathlib import Path

IGNORED = {"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
           "CMakeFiles", "build", ".build"}
LIMIT = 16 * 1024 * 1024


def directory(path):
    if not path or not Path(path).is_dir():
        raise ValueError(f"expected an existing directory, got {path!r}")
    return Path(path).resolve(strict=True)


def read(path, remaining=LIMIT):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"expected a regular file at {path}")
    with path.open("rb") as stream:
        data = stream.read(remaining + 1)
    if len(data) > remaining:
        raise ValueError(f"size limit exceeded at {path}")
    return data


def tree(root):
    digest = hashlib.sha256()
    remaining = LIMIT
    entries = 0

    def visit(folder):
        nonlocal entries, remaining
        if folder.is_symlink():
            raise ValueError(f"unsupported subject link at {folder}")
        children = []
        for child in folder.iterdir():
            entries += 1
            if entries > 4096:
                raise ValueError(f"too many entries in {root}")
            if child.is_symlink():
                raise ValueError(f"unsupported subject link at {child}")
            if child.name == ".git" or (child.is_dir() and child.name in IGNORED):
                continue
            children.append(child)
        for child in sorted(children):
            if child.is_dir():
                visit(child)
            else:
                data = read(child, remaining)
                remaining -= len(data)
                digest.update(os.fsencode(child.relative_to(root)) + b"\0")
                digest.update(len(data).to_bytes(8, "big"))
                digest.update(data)

    visit(root)
    return digest.hexdigest()


def _source_set(paths):
    """Fingerprint nearby helpers used by the experiment or the verifier."""
    digest = hashlib.sha256()
    remaining = LIMIT
    for path in sorted(paths):
        data = read(path, remaining)
        remaining -= len(data)
        digest.update(os.fsencode(path.name) + b"\0")
        digest.update(len(data).to_bytes(8, "big"))
        digest.update(data)
    return digest.hexdigest()


def snapshot(root, subjects):
    manifest = read(root / "experiment.json")
    driver = read(root / "driver.py")
    return manifest, {
        "manifest": hashlib.sha256(manifest).hexdigest(),
        "driver": hashlib.sha256(driver).hexdigest(),
        "helpers": _source_set(p for p in root.glob("driver.*") if p.name != "driver.py"),
        "engine": _source_set(Path(__file__).parent.glob("*.py")),
        **{side: tree(path) for side, path in subjects.items()},
    }
