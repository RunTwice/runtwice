import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from runtwice import __main__ as cli
from runtwice.doctor import detect_project
from runtwice.guidance import TOPICS


def invoke(*args):
    with patch.object(sys, "argv", ["runtwice", *args]), \
         patch.object(sys, "stdout", new_callable=io.StringIO) as out:
        code = cli.main()
        return code, out.getvalue()


class GuidanceAndDoctorTests(unittest.TestCase):
    def test_guidance_map_and_all_12_topics(self):
        code, out = invoke("guidance", "--json")
        self.assertEqual(code, 0)
        data = json.loads(out)
        ids = [t["id"] for t in data["topics"]]
        self.assertEqual(
            ids,
            [
                "compose", "fuzz", "differential", "formal", "invariants",
                "mutation", "dst", "concurrency", "perf", "compat", "interop", "property",
            ],
        )

        for item in TOPICS:
            code, out = invoke("guidance", item["id"], "--json")
            self.assertEqual(code, 0)
            card = json.loads(out)
            self.assertEqual(card["id"], item["id"])
            self.assertGreater(len(card["content"].strip()), 150)
            if item["id"] != "compose":
                self.assertIn("LLM white-box synthesis", card["content"])
                self.assertIn("Deterministic judge", card["content"])

    def test_guidance_unknown_topic(self):
        code, out = invoke("guidance", "nonexistent", "--json")
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(out)["verdict"], "invalid")

    def test_doctor_pure_ground_truth_and_local_venvs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app.py").write_text("x = 1\n", encoding="utf-8")
            (root / "openapi.yaml").write_text("openapi: 3.0.0\n", encoding="utf-8")
            (root / "tests").mkdir()
            (root / "tests" / "test_app.py").write_text("pass\n", encoding="utf-8")
            vbin = root / ".venv" / "bin"
            vbin.mkdir(parents=True)
            vpy = vbin / "python"
            vpy.write_text("#!/bin/sh\n", encoding="utf-8")
            os.chmod(vpy, 0o755)

            proj = detect_project(root)
            self.assertIn("python", proj["languages"])
            self.assertIn("openapi.yaml", proj["openapi_files"])
            self.assertIn("tests", proj["test_dirs"])
            self.assertEqual(proj["local_venvs"], [str(vpy.resolve())])
            # No static heuristic recommendation fields
            self.assertNotIn("oss_search_hints", proj)
            self.assertNotIn("suggested_topics", proj)

            code, out = invoke("doctor", str(root), "--json")
            self.assertEqual(code, 0)
            env = json.loads(out)
            engine_ids = {e["id"]: e["status"] for e in env["engines"]}
            self.assertEqual(engine_ids["runtwice-patches"], "ready")
            self.assertEqual(engine_ids["runtwice-mutate"], "ready")
            self.assertEqual(engine_ids["runtwice-compare"], "ready")

    def test_doctor_missing_path(self):
        code, out = invoke("doctor", "/tmp/definitely-missing-runtwice-dir-xyz", "--json")
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(out)["verdict"], "invalid")

    def test_companion_engines_racepin_and_subsim_wired(self):
        code, out = invoke("doctor", ".", "--json")
        self.assertEqual(code, 0)
        engines = {e["id"]: e for e in json.loads(out)["engines"]}
        self.assertIn("racepin", engines)
        self.assertEqual(engines["racepin"]["topic"], "concurrency")
        self.assertIn("subsim", engines)
        self.assertEqual(engines["subsim"]["topic"], "dst")

        code, out = invoke("guidance", "--json")
        self.assertEqual(code, 0)
        by_id = {t["id"]: t for t in json.loads(out)["topics"]}
        self.assertIn("racepin", by_id["concurrency"]["local_engines"])
        self.assertIn("subsim", by_id["dst"]["local_engines"])

        _, conc = invoke("guidance", "concurrency", "--json")
        self.assertIn("https://github.com/RunTwice/racepin", json.loads(conc)["content"])
        _, dst = invoke("guidance", "dst", "--json")
        self.assertIn("https://github.com/RunTwice/subsim", json.loads(dst)["content"])
