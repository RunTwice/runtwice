import json
from pathlib import Path
import tempfile
import unittest

from runtwice import identity, verify


class PinnedTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.pair = Path(tmp.name)
        self.root = self.pair / "example"
        self.root.mkdir()
        (self.root / "experiment.json").write_text("{}")
        (self.root / "driver.py").write_text('raise AssertionError("invalid selection was run")')
        self.pins = {"before":"a"*40,"after":"b"*40,"paths":["source"],
                     "dependencies":{"lib":{"revision":"c"*40,"paths":["api.py"]}}}
        self.meta = {}
        for side in ("before", "after"):
            folder = self.pair / side
            (folder / "source").mkdir(parents=True)
            (folder / "source/main.py").write_text(side)
            (folder / "lib").mkdir()
            (folder / "lib/api.py").write_text("data")
            self.meta[side] = dict(sha256=identity.tree(folder), revision=self.pins[side],
                                    files=[{"path":"source/main.py"}],
                                    dependencies={"lib":dict(revision="c"*40, files=[{"path":"api.py"}])})

    def check(self, error):
        (self.root / "sources.json").write_text(json.dumps(self.pins))
        (self.pair / "provenance.json").write_text(json.dumps(self.meta))
        report = verify(self.root, pair=self.pair)
        self.assertFalse(report["ok"])
        self.assertFalse(report["seconds"])
        self.assertIn(error, str(report["errors"]))

    def test_mismatch(self):
        self.check("experiment.json")
        self.meta["before"]["revision"] = "f"*40
        self.check("revision mismatch")
        self.meta["before"]["revision"] = "a"*40
        self.pins["dependencies"]["lib"]["revision"] = "e"*40
        self.check("lib revision mismatch")

    def test_stale_source(self):
        (self.pair / "after/source/main.py").write_text("updated")
        self.check("differs from prepared tree")

    def test_changed_selection(self):
        self.pins["paths"].append("missing")
        self.check("missing selected paths")
