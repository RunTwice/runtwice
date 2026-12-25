"""Exercise the prepare CLI with synthetic Git responses and temporary files."""

from contextlib import redirect_stderr
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from runtwice import extract, identity, prepare

A, B, D = (c * 40 for c in "abd")


class Preparation(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / "repo"
        self.lib = self.root / "library"
        self.repo.mkdir()
        self.lib.mkdir()
        self.out = self.root / "pair"
        self.source = self.root / "sources.json"
        self.spec = dict(before=A, after=B, paths=["src"],
                         dependencies={"lib": dict(revision=D, paths=["timer"])})
        self.binding = ["--dep", f"lib={self.lib}"]
        self.entries = {A: ("src/a", b"one"), B: ("src/a", b"two"),
                        D: ("timer/t", b"tick")}
        self.blobs = {}
        self.reads = []
        self.dep_mode = "100644"
        mock = patch.object(extract, "git", side_effect=self.git)
        mock.start()
        self.addCleanup(mock.stop)

    def git(self, repo, command, *args, limit=256):
        if command == "rev-parse":
            return b"sha1\nfalse\ntrue\n\n"
        if command == "ls-tree":
            rev = args[2]
            self.assertEqual(repo, self.lib if rev == D else self.repo)
            path, data = self.entries[rev]
            oid = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
            self.blobs[oid] = data
            mode = self.dep_mode if rev == D else "100644"
            return f"{mode} blob {oid} {len(data)}\t{path}\0".encode()
        self.assertEqual(command, "cat-file")
        if args[0] == "-t":
            return b"commit\n"
        self.reads.append(repo)
        return self.blobs[args[1]]

    def invoke(self, args=None, *, success=False, raw=None):
        self.source.write_text(raw or json.dumps(self.spec), encoding="utf-8")
        argv = ["prepare", str(self.root), "--repo", str(self.repo), "--out", str(self.out)]
        argv.extend(self.binding if args is None else args)
        previous = set(self.root.iterdir())
        with patch("sys.argv", argv), redirect_stderr(io.StringIO()):
            if success:
                prepare.main()
            else:
                with self.assertRaises(SystemExit) as error:
                    prepare.main()
                self.assertEqual(error.exception.code, 2)
                self.assertEqual(set(self.root.iterdir()), previous)

    def test_fixed_dependency_and_final_identities(self):
        self.invoke(success=True)
        raw = (self.out / "provenance.json").read_text()
        self.assertNotIn(str(self.root), raw)
        meta = json.loads(raw)
        for side, rev in (("before", A), ("after", B)):
            folder = self.out / side
            self.assertEqual(meta[side]["sha256"], identity.tree(folder))
            dep = meta[side]["dependencies"]["lib"]
            for base, record, commit in ((folder, meta[side], rev), (folder / "lib", dep, D)):
                path, data = self.entries[commit]
                self.assertEqual(record["revision"], commit)
                self.assertEqual((base / path).read_bytes(), data)
                item, = record["files"]
                self.assertEqual(item["path"], path)
                self.assertEqual(item["sha256"], hashlib.sha256(data).hexdigest())
                self.assertEqual(self.blobs[item["blob"]], data)
        self.assertEqual(self.reads.count(self.lib), 1)
        self.invoke()
        self.assertEqual((self.out / "provenance.json").read_text(), raw)

    def test_optional_dependencies(self):
        del self.spec["dependencies"]
        self.invoke()  # Unexpected binding
        self.invoke([], success=True)
        self.assertEqual((self.out / "before/src/a").read_bytes(), b"one")

    def test_empty_dependencies_and_publication_collision(self):
        self.spec["dependencies"] = {}
        self.invoke([], success=True)
        staged = self.root / "staged"
        staged.mkdir()
        # Simulate another writer winning after the last existence check.
        with patch.object(prepare.os.path, "lexists", return_value=False):
            with self.assertRaises(FileExistsError):
                prepare.publish(self.out, staged)
        self.assertTrue(self.out.is_dir())
        self.assertEqual(list(staged.iterdir()), [])

    def test_strict_manifest_and_bindings(self):
        raw = json.dumps(self.spec)
        self.invoke(raw=raw.replace('"revision":', '"revision":"HEAD","revision":'))
        for change in (dict(url="x"), dict(paths="src"), dict(paths=["src", "src/a"]),
                       dict(before="HEAD"), dict(dependencies=[]), dict(paths=["file:src"])):
            self.invoke(raw=json.dumps({**self.spec, **change}))
        for args in ([], self.binding * 2, ["--dep", f"other={self.lib}"]):
            self.invoke(args)
        dep = self.spec["dependencies"]["lib"]
        for name in ("../lib", "src", "SRC", ".git", "build", "NUL", "x/y", "bad="):
            self.spec["dependencies"] = {name: dep}
            self.invoke(["--dep", f"{name}={self.lib}"])
        self.assertFalse(self.reads)

    def test_combined_limits_before_blob_reads(self):
        with patch.object(extract, "ENTRIES", 4):
            self.invoke()
        with patch.object(extract, "LIMIT", 6):
            self.invoke()
        self.assertFalse(self.reads)
        with patch.object(extract, "ENTRIES", 5), patch.object(extract, "LIMIT", 7):
            self.invoke(success=True)

    def test_links_and_existing_empty_output(self):
        self.dep_mode = "120000"
        self.invoke()
        self.dep_mode = "100644"
        link = self.root / "link"
        link.symlink_to(self.lib)
        self.invoke(["--dep", f"lib={link}"])
        self.out.mkdir()
        self.invoke()
        self.out.rmdir()
        self.source.unlink()
        self.source.symlink_to(self.lib / "manifest")
        self.invoke()
        self.assertFalse(self.reads)

    def test_failed_copy_and_equal_trees_leave_no_pair(self):
        with patch.object(prepare.shutil, "copytree", side_effect=OSError("copy failed")):
            self.invoke()
        self.entries[B] = self.entries[A]
        self.invoke()
