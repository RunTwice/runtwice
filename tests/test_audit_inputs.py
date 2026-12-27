"""Bad audit inputs should return a usable verdict before starting a runner."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from runtwice import __main__ as cli
from runtwice import audit

VALID = {"executed_seeds": 1, "sut_calls": 3, "oracle_checks": 2, "sample_trace_hashes": {"1": "abc"}}


class AuditInputTests(unittest.TestCase):
    def invalid(self, *args):
        output = io.StringIO()
        with redirect_stdout(output):
            rc = cli.main(["audit", *args, "--json"])
        self.assertEqual(rc, 2, output.getvalue())
        report = json.loads(output.getvalue())
        self.assertEqual(report["verdict"], "invalid", report)
        self.assertTrue(report["reason"])
        return report

    def test_optional_failure_hash_must_be_a_string_even_with_valid_samples(self):
        for value in (0, False, 3.5, [], {"1": "abc"}):
            with self.subTest(value=value):
                report = audit.audit_receipt({**VALID, "failure_trace_hash": value})
                self.assertEqual(report["verdict"], "invalid", report)
                self.assertIn("failure_trace_hash", report["reason"])
        for value in (None, "", "abc"):
            report = audit.audit_receipt({**VALID, "failure_trace_hash": value}, require_trace_hash=True)
            self.assertEqual(report["verdict"], "pass", report)

    def test_second_run_rejects_malformed_hash_before_comparison(self):
        second = {**VALID, "failure_trace_hash": 42}
        with (
            patch.object(audit, "_exec_once", return_value=(0, "", "", 0.01, False)),
            patch.object(audit, "_try_load_receipt", side_effect=[(VALID, None), (second, None)]),
        ):
            report = self.invalid("--run", "test", "--determinism-check")
        self.assertEqual(report["failed_run"], 2)
        self.assertIn("failure_trace_hash", report["reason"])
        self.assertNotIn("hash_diffs", report)

    def test_invalid_timeouts_do_not_start_a_command(self):
        with patch.object(audit, "_exec_once") as run:
            for mode in ("--run", "--replay"):
                for value in ("0", "-1", "nan", "inf", "-inf"):
                    with self.subTest(mode=mode, value=value):
                        report = self.invalid(mode, "test", "--timeout=" + value)
                        self.assertIn("timeout", report["reason"])
            run.assert_not_called()

    def test_output_paths_are_validated_before_removing_a_receipt(self):
        with tempfile.TemporaryDirectory() as td, patch.object(audit, "_exec_once") as run:
            path = Path(td) / "existing.json"
            path.write_text("original", encoding="utf-8")
            for option in ("--receipt", "--bundle-out"):
                for bad in (td, str(path / "child.json")):
                    with self.subTest(option=option, bad=bad):
                        self.invalid("--run", "test", option, bad)
            self.invalid("--run", "test", "--receipt", str(path), "--bundle-out", str(path))
            self.assertEqual(path.read_text(encoding="utf-8"), "original")
            run.assert_not_called()

    def test_io_errors_give_structured_diagnostics(self):
        with patch.object(audit, "_exec_once", side_effect=PermissionError("receipt unavailable")):
            report = self.invalid("--run", "test", "--determinism-check")
            self.assertIn("receipt unavailable", report["reason"])
            self.assertEqual(report["failed_run"], 1)
        with (
            tempfile.TemporaryDirectory() as td,
            patch.object(audit, "_exec_once", return_value=(1, "", "failed", 0.01, False)),
            patch.object(Path, "write_text", side_effect=OSError("disk full")),
        ):
            report = self.invalid("--run", "test", "--bundle-out", str(Path(td) / "failure.json"))
            self.assertIn("disk full", report["reason"])
            self.assertEqual(report["returncode"], 1)

    def test_replay_rejects_invalid_failure_hash_in_bundle_or_receipt(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "bundle.json"
            path.write_text(json.dumps({"cmd": "test", "failure_trace_hash": False}), encoding="utf-8")
            with patch.object(audit, "_exec_once") as run:
                self.assertIn("failure_trace_hash", self.invalid("--replay", str(path))["reason"])
                run.assert_not_called()
            path.write_text(json.dumps({"cmd": "test", "failure_trace_hash": "abc"}), encoding="utf-8")
            with (
                patch.object(audit, "_exec_once", return_value=(1, "", "", 0.01, False)),
                patch.object(audit, "_try_load_receipt", return_value=({"failure_trace_hash": 3}, None)),
            ):
                self.assertIn("failure_trace_hash", self.invalid("--replay", str(path))["reason"])
