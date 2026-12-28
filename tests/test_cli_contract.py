"""Check command boundaries and the packaged first-run exercise."""

import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from runtwice import __main__ as cli
from runtwice.patches import run_semantic_patches


class CommandContractTests(unittest.TestCase):
    def test_no_silently_ignored_evidence_requirements(self):
        for options in (
            "audit - --determinism-check",
            "audit --replay saved.json --require-trace-hash",
            "audit --replay saved.json --min-seeds 10",
            "audit --replay saved.json --require-faults",
            "audit --replay saved.json --require-fault-site net.drop",
            "audit --run test --cmd other",
            "audit result.json --bundle-out bundle.json",
            "patches --demo faults.json",
            "patches --demo --test-cmd test",
            "patches --demo --check",
            "patches --demo --test-report go-json",
            "patches --demo --require-execution",
            "patches --demo --cargo-cache run",
            "patches",
        ):
            with (
                self.subTest(options=options),
                redirect_stderr(io.StringIO()),
                self.assertRaises(SystemExit) as error,
            ):
                cli.main(options.split())
            self.assertEqual(error.exception.code, 2)

    def test_non_finite_limits_are_invalid(self):
        with tempfile.TemporaryDirectory() as td:
            for option in ("budget_s", "per_test_timeout_s"):
                for value in (float("nan"), float("inf"), -1):
                    result = run_semantic_patches(td, "unused", **{option: value})
                    self.assertEqual(result["verdict"], "invalid")
                    self.assertIn("finite", result["reason"])

    def test_demo_verifies_controls_without_touching_caller(self):
        with tempfile.TemporaryDirectory() as td:
            before = Path.cwd()
            try:
                os.chdir(td)
                with redirect_stdout(io.StringIO()) as out:
                    rc = cli.main(["patches", "--demo", "--json"])
            finally:
                os.chdir(before)
            self.assertEqual(Path.cwd(), before)
            result = json.loads(out.getvalue())
            self.assertEqual(rc, 0, result)
            self.assertTrue(result["demo"])
            self.assertEqual(result["weak"]["survived"], 1)
            self.assertEqual(result["strong"]["killed"], 1)
            self.assertEqual(list(Path(td).iterdir()), [])

    def test_demo_will_not_claim_success_if_a_check_cannot_run(self):
        with (
            patch(
                "runtwice.demo.run_semantic_patches",
                return_value={"verdict": "invalid", "reason": "no runner"},
            ),
            redirect_stdout(io.StringIO()) as out,
        ):
            self.assertEqual(cli.main(["patches", "--demo"]), 2)
        self.assertIn("no runner", out.getvalue())

    def test_text_output_surfaces_missing_evidence(self):
        report = {
            "verdict": "inconclusive",
            "reason": "incomplete",
            "untested_ids": ["cap"],
            "results": [
                {
                    "id": "margin",
                    "file": "cart.py",
                    "seconds": 1.1,
                    "outcome": "unattributed",
                    "detail": "worker disconnected",
                }
            ],
        }
        with redirect_stdout(io.StringIO()) as out:
            cli._print_patches(report)
        self.assertIn("worker disconnected", out.getvalue())
        self.assertIn("untested: cap", out.getvalue())

    def test_invalid_min_executed_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "f.json"
            p.write_text(json.dumps([{"id": "a", "file": "x.py", "find": "1", "replace": "2"}]))
            res = run_semantic_patches(td, p, "true", min_executed=0)
            self.assertEqual(res["verdict"], "invalid")
            self.assertIn("min_executed", res["reason"])
