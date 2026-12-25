"""Synthetic Git responses only. No repositories or revisions are created."""

import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from runtwice import extract as ex

A, B = "a" * 40, "b" * 40


def oid(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def entry(path, data=b"", mode="100644", kind="blob", size=None):
    length = len(data) if size is None else size
    return f"{mode} {kind} {oid(data)} {length}\t{path}\0".encode()


class Extraction(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.out = self.root / "out"
        self.listings = {A: entry("src/x", b"one"), B: entry("src/x", b"two")}
        self.blobs = {oid(data): data for data in (b"one", b"two", b"")}
        self.types = {}
        self.reads = []
        mock = patch.object(ex, "git", side_effect=self.git)
        mock.start()
        self.addCleanup(mock.stop)

    def git(self, repo, command, *args, limit=256):
        self.assertEqual(repo, self.repo)
        if command == "rev-parse":
            return b"sha1\nfalse\ntrue\n\n"
        if command == "ls-tree":
            return self.listings[args[2]]
        self.assertEqual(command, "cat-file")
        if args[0] == "-t":
            return self.types.get(args[1], b"commit\n")
        self.reads.append(args[1])
        return self.blobs[args[1]]

    def run_cli(self, *extra, success=False):
        argv = ["extract", "--repo", str(self.repo), "--before", A.upper(),
                "--after", B, "--out", str(self.out), *extra]
        with patch.object(sys, "argv", argv), contextlib.redirect_stderr(io.StringIO()):
            if success:
                ex.main()
            else:
                with self.assertRaises(SystemExit) as error:
                    ex.main()
                self.assertEqual(error.exception.code, 2)
                self.assertEqual(list(self.root.iterdir()), [self.repo])

    def test_pair_and_portable_provenance(self):
        name = "notes [1].txt"
        for rev in (A, B):
            self.listings[rev] += entry(name, mode="100755")
        self.run_cli("--path", "src", "--path", name, success=True)
        meta = json.loads((self.out / "provenance.json").read_bytes())
        self.assertEqual(set(meta), {"before", "after"})
        for side, rev, data in (("before", A, b"one"), ("after", B, b"two")):
            folder = self.out / side
            files = [(name, b""), ("src/x", data)]
            self.assertEqual(sorted(p.relative_to(folder).as_posix()
                                    for p in folder.rglob("*") if p.is_file()),
                             [name, "src/x"])
            for path, value in files:
                self.assertEqual((folder / path).read_bytes(), value)
            self.assertEqual(meta[side], dict(revision=rev, files=[
                dict(path=path, blob=oid(value), sha256=hashlib.sha256(value).hexdigest())
                for path, value in files]))

    def test_usage_and_paths(self):
        self.run_cli()
        for path in ("", ".", "..", "/src", "C:/src", "src/../x", "src//x",
                     "./src", "src/", "src\\x", ".git/config", "build/x", "a\nb"):
            with self.subTest(path=path):
                self.run_cli("--path", path)
        for extra in (("--path", "src"), ("--path", "src/x"), ("--after", A),
                      ("--unknown",), ("--pa", "file")):
            self.run_cli("--path", "src", *extra)

    def test_revisions(self):
        for rev in ("HEAD", "a" * 7, A + "^", "z" * 40, "a" * 64):
            with self.assertRaises(ValueError):
                ex.extract(self.repo, rev, B, self.out, ["src"])
        for kind in (b"tree\n", b"blob\n", b"tag\n"):
            self.types[B] = kind
            self.run_cli("--path", "src")
        self.assertFalse(self.reads)

    def test_preflight_before_reading_any_blobs(self):
        for bad in (b"", entry("src/x", mode="120000"),
                    entry("src/x", mode="160000", kind="commit", size="-"),
                    entry("src/x", size=ex.LIMIT + 1), entry("src/y"),
                    entry("src/build/x"), entry("src/../x"), entry("outside"),
                    entry("src/x")[:-1], entry("src/x") * 2):
            with self.subTest(record=bad):
                self.listings[B] = bad
                self.run_cli("--path", "src")
        self.assertFalse(self.reads)

    def test_cumulative_limits_count_parent_once(self):
        for rev in (A, B):
            self.listings[rev] += entry("src/y", b"one")
        with patch.object(ex, "ENTRIES", 2):
            self.run_cli("--path", "src")
        with patch.object(ex, "LIMIT", 5):
            self.run_cli("--path", "src")
        self.assertFalse(self.reads)
        with patch.object(ex, "ENTRIES", 3), patch.object(ex, "LIMIT", 6):
            self.run_cli("--path", "src", success=True)

    def test_cleanup_after_first_export(self):
        for value in (b"tw", b"bad"):
            self.blobs[oid(b"two")] = value
            self.run_cli("--path", "src/x")
        self.assertIn(oid(b"two"), self.reads)
        self.listings[B] = self.listings[A]
        self.run_cli("--path", "src/x")

    def test_local_directories(self):
        for repo, out in ((self.root / "absent", self.out),
                          (self.repo, self.repo / "pair"),
                          (self.repo, self.out / "pair")):
            with self.assertRaises(ValueError):
                ex.extract(repo, A, B, out, ["src"])
        self.assertFalse(self.reads)

    def test_existing_output_and_links(self):
        self.out.mkdir()
        marker = self.out / "keep"
        marker.write_bytes(b"keep")
        link = self.root / "link"
        link.symlink_to(self.out)
        dangling = self.root / "missing"
        dangling.symlink_to(self.root / "absent")
        for out in (self.out, marker, link, dangling, link / "child"):
            with self.assertRaises(ValueError):
                ex.extract(self.repo, A, B, out, ["src"])
        self.assertEqual(marker.read_bytes(), b"keep")
        self.assertTrue(dangling.is_symlink())
        self.assertFalse(self.reads)
