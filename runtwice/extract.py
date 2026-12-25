"""Export two small, matching selections from trusted local Git history."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from .identity import IGNORED, LIMIT, tree

ENTRIES = 4096


def git(repo, *args, limit=256):
    # Do not inherit repository overrides, tracing, credentials or config.
    env = dict(PATH=os.environ["PATH"], GIT_CONFIG_NOSYSTEM="1",
               GIT_CONFIG_GLOBAL=os.devnull, GIT_ALLOW_PROTOCOL="",
               GIT_CEILING_DIRECTORIES=str(repo.parent),
               GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0",
               GIT_TERMINAL_PROMPT="0", LC_ALL="C")
    command = ["git", "--no-replace-objects", "--literal-pathspecs",
               "-C", str(repo), *args]
    with subprocess.Popen(command, env=env, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as proc:
        data = proc.stdout.read(limit + 1)
        if len(data) > limit:
            proc.kill()
            raise ValueError(f"oversized git {args[0]} result")
        if proc.wait():
            raise ValueError(f"git {args[0]} failed in local repository")
        return data


def components(path):
    parts = path.split("/")
    if len(parts) > 256 or len(path.encode("utf-8")) > 4095:
        raise ValueError("source path too deep or long")
    if (not path.strip() or "\\" in path or re.match(r"[A-Za-z]:", path)
            or any(ord(c) < 32 for c in path)
            or any(p in ("", ".", "..", ".git") for p in parts)
            or any(p in IGNORED for p in parts[:-1])):
        raise ValueError(f"invalid or excluded source path {path!r}")
    return parts


def selections(paths):
    if not 1 <= len(paths) <= ENTRIES:
        raise ValueError("invalid selection count")
    roots = set()
    for path in sorted(paths):
        parts = components(path)
        if any("/".join(parts[:i]) in roots for i in range(1, len(parts) + 1)):
            raise ValueError(f"duplicate or overlapping selection {path!r}")
        roots.add(path)
    return roots


def inventory(repo, revision, roots, width):
    if (not re.fullmatch(f"[0-9a-f]{{{width}}}", revision)
            or git(repo, "cat-file", "-t", revision) != b"commit\n"):
        raise ValueError(f"expected a full commit ID, got {revision!r}")
    listing = git(repo, "ls-tree", "-rlz", "--full-tree", revision, "--",
                  *sorted(roots), limit=4 * 1024 * 1024)
    files = {}
    directories = set()
    remaining = LIMIT
    if listing and not listing.endswith(b"\0"):
        raise ValueError("incomplete tree listing")
    for record in listing.decode("utf-8").split("\0")[:-1]:
        header, path = record.split("\t", 1)
        mode, kind, blob, size = header.split()
        if (mode not in ("100644", "100755") or kind != "blob"
                or not re.fullmatch(f"[0-9a-f]{{{width}}}", blob)
                or not size.isdecimal() or path in files):
            raise ValueError(f"expected a unique regular blob at {path!r}")
        parts = components(path)
        prefixes = ["/".join(parts[:i]) for i in range(1, len(parts) + 1)]
        if not roots.intersection(prefixes):
            raise ValueError(f"unexpected path {path!r}")
        directories.update(prefixes[:-1])
        size = int(size)
        remaining -= size
        if len(directories) + len(files) + 1 > ENTRIES or remaining < 0:
            raise ValueError("subject exceeds verifier limits")
        files[path] = (blob, size)
    missing = roots - directories - files.keys()
    if missing:
        raise ValueError(f"missing or empty selection at {revision}: {min(missing)}")
    return files


def export(repo, folder, revision, files, algorithm):
    folder.mkdir()
    records = []
    for path, (blob, size) in sorted(files.items()):
        data = git(repo, "cat-file", "blob", blob, limit=size)
        digest = hashlib.new(algorithm, f"blob {size}\0".encode())
        digest.update(data)
        if len(data) != size or digest.hexdigest() != blob:
            raise ValueError(f"blob mismatch at {path!r}")
        target = folder / path
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(data)
        records.append(dict(path=path, blob=blob, sha256=hashlib.sha256(data).hexdigest()))
    return dict(revision=revision, files=records)


def extract(repo, before, after, out, paths):
    if not repo or not out:
        raise ValueError("expected repository and output paths")
    repo, out = Path(repo), Path(out)
    for location in (repo, out):
        if any(p.is_symlink() for p in (location, *location.parents)):
            raise ValueError(f"symlink in local path {location}")
    if not repo.is_dir() or not out.parent.is_dir() or os.path.lexists(out):
        raise ValueError("need existing repository, existing output parent and fresh output")
    repo = repo.resolve(strict=True)
    if out.parent.resolve(strict=True).is_relative_to(repo):
        raise ValueError("output must be outside the input repository")
    if (repo / ".git").is_symlink():
        raise ValueError("linked .git directory")
    roots = selections(paths)
    info = git(repo, "rev-parse", "--show-object-format", "--is-bare-repository",
               "--is-inside-work-tree", "--show-prefix").decode().splitlines()
    if info[1:] not in (["false", "true", ""], ["true", "false", ""]):
        raise ValueError("expected a Git repository root")
    algorithm = info[0]
    if algorithm not in ("sha1", "sha256"):
        raise ValueError("unsupported Git object format")
    revisions = dict(before=before.lower(), after=after.lower())
    width = hashlib.new(algorithm).digest_size * 2
    plans = {side: inventory(repo, rev, roots, width) for side, rev in revisions.items()}
    if plans["before"].keys() != plans["after"].keys():
        raise ValueError("selected file sets differ between revisions")
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        pair = Path(tmp) / "pair"
        pair.mkdir()
        provenance = {side: export(repo, pair / side, rev, plans[side], algorithm)
                      for side, rev in revisions.items()}
        if tree(pair / "before") == tree(pair / "after"):
            raise ValueError("selected subject trees are identical")
        (pair / "provenance.json").write_text(
            json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
        if os.path.lexists(out):
            raise ValueError("output already exists")
        pair.rename(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ("repo", "before", "after", "out"):
        parser.add_argument("--" + name, required=True, action="append")
    parser.add_argument("--path", required=True, action="append")
    args = vars(parser.parse_args())
    paths = args.pop("path")
    if any(len(values) != 1 for values in args.values()):
        parser.error("only --path may repeat")
    try:
        extract(**{k: v[0] for k, v in args.items()}, paths=paths)
    except (OSError, ValueError, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
