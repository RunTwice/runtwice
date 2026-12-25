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
    def test_guidance_matrix_all_16_topics_ordered_entry_to_systems(self):
        code, out = invoke("guidance", "--json")
        self.assertEqual(code, 0)
        data = json.loads(out)
        ids = [t["id"] for t in data["topics"]]
        self.assertEqual(
            ids,
            [
                "compose", "baseline", "mutation", "property", "e2e", "usability",
                "fuzz", "differential", "invariants", "security", "perf", "compat", "interop",
                "formal", "concurrency", "dst",
            ],
        )
        for row in data["topics"]:
            self.assertNotIn("local_engines", row)
            self.assertIn(row["tier"], ("entry", "core", "systems"))
            self.assertIsInstance(row["recommended_tools"], list)
            self.assertGreater(len(row["recommended_tools"]), 0)

        code, text_out = invoke("guidance")
        self.assertEqual(code, 0)
        self.assertIn("Verification Matrix", text_out)
        self.assertIn("[entry", text_out)
        self.assertIn("[core", text_out)
        self.assertIn("[systems", text_out)
        self.assertIn("Playwright", text_out)
        self.assertIn("semgrep", text_out)
        self.assertIn("axe-core", text_out)
        self.assertIn("RunTwice/racepin", text_out)
        self.assertIn("RunTwice/subsim", text_out)

        for item in TOPICS:
            code, out = invoke("guidance", item["id"], "--json")
            self.assertEqual(code, 0)
            card = json.loads(out)
            self.assertEqual(card["id"], item["id"])
            self.assertEqual(card["tier"], item["tier"])
            self.assertGreater(len(card["content"].strip()), 150)
            if item["id"] != "compose":
                self.assertIn("LLM white-box synthesis", card["content"])
                self.assertIn("Deterministic judge", card["content"])

    def test_security_usability_and_3_stage_loop(self):
        _, sec = invoke("guidance", "security", "--json")
        sec_body = json.loads(sec)["content"]
        self.assertIn("semgrep", sec_body)
        self.assertIn("gitleaks", sec_body)
        self.assertIn("zero-dependency white-box audit", sec_body)

        _, usa = invoke("guidance", "usability", "--json")
        usa_body = json.loads(usa)["content"]
        self.assertIn("blind-agent", usa_body)
        self.assertIn("axe-core", usa_body)

        _, compose = invoke("guidance", "compose", "--json")
        compose_body = json.loads(compose)["content"]
        self.assertIn("Discover → Reproduce → Verify", compose_body)
        self.assertIn("Scale to project size", compose_body)
        self.assertIn("3-step framework recommendation protocol", compose_body)

        _, out = invoke("guidance", "--json")
        by_id = {t["id"]: t for t in json.loads(out)["topics"]}
        self.assertIn("RunTwice/racepin", by_id["concurrency"]["recommended_tools"])
        self.assertIn("RunTwice/subsim", by_id["dst"]["recommended_tools"])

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
