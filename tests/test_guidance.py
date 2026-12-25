import io
import json
import sys
import unittest
from unittest.mock import patch

from runtwice import __main__ as cli
from runtwice.guidance import TOPICS


def invoke(*args):
    with patch.object(sys, "argv", ["runtwice", *args]), \
         patch.object(sys, "stdout", new_callable=io.StringIO) as out:
        code = cli.main()
        return code, out.getvalue()


class GuidanceMatrixTests(unittest.TestCase):
    def test_guidance_matrix_all_12_topics_and_no_host_probe(self):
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
        for row in data["topics"]:
            self.assertNotIn("local_engines", row)
            self.assertIsInstance(row["recommended_tools"], list)
            self.assertGreater(len(row["recommended_tools"]), 0)

        # Text mode also renders cleanly with representative tools
        code, text_out = invoke("guidance")
        self.assertEqual(code, 0)
        self.assertIn("Verification Matrix", text_out)
        self.assertIn("go test -fuzz", text_out)
        self.assertIn("RunTwice/racepin", text_out)
        self.assertIn("RunTwice/subsim", text_out)

        for item in TOPICS:
            code, out = invoke("guidance", item["id"], "--json")
            self.assertEqual(code, 0)
            card = json.loads(out)
            self.assertEqual(card["id"], item["id"])
            self.assertGreater(len(card["content"].strip()), 150)
            if item["id"] != "compose":
                self.assertIn("LLM white-box synthesis", card["content"])
                self.assertIn("Deterministic judge", card["content"])

    def test_companion_engines_and_missing_framework_guidance(self):
        _, out = invoke("guidance", "--json")
        by_id = {t["id"]: t for t in json.loads(out)["topics"]}
        self.assertIn("RunTwice/racepin", by_id["concurrency"]["recommended_tools"])
        self.assertIn("RunTwice/subsim", by_id["dst"]["recommended_tools"])

        _, conc = invoke("guidance", "concurrency", "--json")
        self.assertIn("https://github.com/RunTwice/racepin", json.loads(conc)["content"])
        _, dst = invoke("guidance", "dst", "--json")
        self.assertIn("https://github.com/RunTwice/subsim", json.loads(dst)["content"])
        _, compose = invoke("guidance", "compose", "--json")
        self.assertIn("recommend and introduce", json.loads(compose)["content"])

    def test_guidance_unknown_topic(self):
        code, out = invoke("guidance", "nonexistent", "--json")
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(out)["verdict"], "invalid")

    def test_doctor_command_removed(self):
        with self.assertRaises(ModuleNotFoundError):
            __import__("runtwice.doctor")
        with patch.object(sys, "argv", ["runtwice", "doctor"]), \
             patch.object(sys, "stderr", new_callable=io.StringIO):
            with self.assertRaises(SystemExit) as ctx:
                cli.main()
            self.assertEqual(ctx.exception.code, 2)
