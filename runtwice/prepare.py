"""Prepare a new subject pair from sources.json and trusted local Git roots."""

import argparse
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import re
import shutil
import sys
import tempfile

from . import _fields, _parse, extract, identity

SIDES = ("before", "after")


def local(value):
    path = Path(value)
    if not value or any(p.is_symlink() for p in (path, *path.parents)):
        raise ValueError(f"empty or linked local path {value!r}")
    return path


def selections(spec):
    paths = spec["paths"]
    if not isinstance(paths, list) or not all(isinstance(p, str) and ":" not in p
                                             for p in paths):
        raise ValueError("expected a list of relative source paths without colons")
    return extract.selections(paths)


def manifest(example, bindings):
    doc = _parse(identity.read(local(example) / "sources.json"))
    if isinstance(doc, dict):
        doc.setdefault("dependencies", {})
    _fields(doc, (*SIDES, "paths", "dependencies"), "sources.json")
    deps = doc["dependencies"]
    if not isinstance(deps, dict) or len(deps) > extract.ENTRIES // 2:
        raise ValueError("expected a bounded dependencies object")
    roots = selections(doc)
    reserved = {p.partition("/")[0].casefold() for p in roots} | {
        p.casefold() for p in extract.IGNORED}
    for name, spec in deps.items():
        if (not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,254}", name)
                or name.endswith(".") or PureWindowsPath(name).is_reserved()
                or name.casefold() in reserved):
            raise ValueError(f"invalid or conflicting dependency name {name!r}")
        reserved.add(name.casefold())
        _fields(spec, ("revision", "paths"), name)
    repos = {}
    for binding in bindings:
        name, _, path = binding.partition("=")
        if name in repos or name not in deps or not path:
            raise ValueError("expected one NAME=LOCAL_GIT_PATH per dependency")
        repos[name] = path
    if repos.keys() != deps.keys():
        raise ValueError("missing dependency repository")
    return doc, roots, repos


def repository(path, parent):
    repo = local(path).resolve(strict=True)
    if not repo.is_dir() or (repo / ".git").is_symlink() or parent.is_relative_to(repo):
        raise ValueError("need a local repository root separate from output")
    info = extract.git(repo, "rev-parse", "--show-object-format", "--is-bare-repository",
                       "--is-inside-work-tree", "--show-prefix").decode().splitlines()
    if (info[1:] not in (["false", "true", ""], ["true", "false", ""])
            or info[0] not in ("sha1", "sha256")):
        raise ValueError("expected a Git root with a supported object format")
    return repo, info[0]


class Selection:
    def __init__(self, source, revision, roots):
        if not isinstance(revision, str):
            raise ValueError("expected a full commit ID")
        self.repo, self.algorithm = source
        self.revision = revision.lower()
        width = hashlib.new(self.algorithm).digest_size * 2
        self.files = extract.inventory(self.repo, self.revision, roots, width)

    def usage(self, prefix=""):
        directories = set()
        size = 0
        for path, (_, length) in self.files.items():
            parts = extract.components(prefix + path)
            directories.update("/".join(parts[:i]) for i in range(1, len(parts)))
            size += length
        return len(self.files) + len(directories), size

    def export(self, folder):
        return extract.export(self.repo, folder, self.revision, self.files, self.algorithm)


def publish(pair, out):
    if os.path.lexists(out):
        raise ValueError("output already exists")
    if os.name == "nt":
        pair.rename(out)
        return

    # Ordinary POSIX rename can replace a concurrently created empty directory.
    import ctypes
    libc = ctypes.CDLL(None, use_errno=True)
    src, dst = os.fsencode(pair), os.fsencode(out)
    if sys.platform == "linux" and hasattr(libc, "renameat2"):
        result = libc.renameat2(-100, src, -100, dst, 1)  # AT_FDCWD, RENAME_NOREPLACE
    elif sys.platform == "darwin" and hasattr(libc, "renamex_np"):
        result = libc.renamex_np(src, dst, 4)  # RENAME_EXCL
    else:
        raise ValueError("exclusive directory rename unavailable")
    if result:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error))


def prepare(example, repo, out, bindings):
    doc, roots, repos = manifest(example, bindings)
    out = local(out)
    if os.path.lexists(out) or not out.parent.is_dir():
        raise ValueError("need a fresh output under an existing directory")
    parent = out.parent.resolve(strict=True)
    source = repository(repo, parent)
    primary = {side: Selection(source, doc[side], roots) for side in SIDES}
    if primary["before"].files.keys() != primary["after"].files.keys():
        raise ValueError("selected file sets differ between revisions")
    entries, before_size = primary["before"].usage()
    size = max(before_size, primary["after"].usage()[1])
    fixed = {}
    for name, spec in sorted(doc["dependencies"].items()):
        source = repository(repos[name], parent)
        fixed[name] = Selection(source, spec["revision"], selections(spec))
        count, length = fixed[name].usage(name + "/")
        entries += count
        size += length
        if entries > extract.ENTRIES or size > extract.LIMIT:
            raise ValueError("combined subject exceeds verifier limits")

    with tempfile.TemporaryDirectory(dir=parent) as tmp:
        pair = Path(tmp) / "pair"
        pair.mkdir()
        provenance = {side: primary[side].export(pair / side) for side in SIDES}
        for name, selection in fixed.items():
            folder = pair / "before" / name
            record = selection.export(folder)
            shutil.copytree(folder, pair / "after" / name)
            for side in SIDES:
                provenance[side].setdefault("dependencies", {})[name] = record
        for side in SIDES:
            provenance[side]["sha256"] = identity.tree(pair / side)
        if provenance["before"]["sha256"] == provenance["after"]["sha256"]:
            raise ValueError("selected subject trees are identical")
        (pair / "provenance.json").write_text(
            json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
        publish(pair, out)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("example")
    parser.add_argument("--repo", required=True, action="append")
    parser.add_argument("--out", required=True, action="append")
    parser.add_argument("--dep", action="append", default=[], metavar="NAME=LOCAL_GIT_PATH")
    args = parser.parse_args()
    if len(args.repo) != 1 or len(args.out) != 1:
        parser.error("only --dep may repeat")
    try:
        prepare(args.example, args.repo[0], args.out[0], args.dep)
    except (OSError, ValueError, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
