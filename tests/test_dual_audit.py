"""End-to-end checks for audit --run with one or two fresh receipts."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from runtwice.audit import run_dst

VALID = {
    "executed_seeds": 10,
    "passed_seeds": 10,
    "failed_seeds": 0,
    "sut_calls": 30,
    "oracle_checks": 20,
    "total_faults": 1,
    "fault_sites": {"disk.write": 1},
    "sample_trace_hashes": {"7": "abc"},
}

# The driver supplies independent receipts without relying on the auditor's
# choice of temporary filenames. The exit code is zero even for a hollow run.
DRIVER = """\
import os
from pathlib import Path

first = Path("first.json")
source = first if first.exists() else Path("second.json")
if source.exists():
    Path(os.environ["RUNTWICE_DST_RECEIPT"]).write_bytes(source.read_bytes())
    source.unlink()
"""


class DualAuditTests(unittest.TestCase):
    def check_pair(self, second, expected_code, verdict, *, first=VALID):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            path = root / "kept.json"
            (root / "driver.py").write_text(DRIVER, encoding="utf-8")
            (root / "first.json").write_text(json.dumps(first), encoding="utf-8")
            if second is not None:
                raw = second if isinstance(second, str) else json.dumps(second)
                (root / "second.json").write_text(raw, encoding="utf-8")
            proc = subprocess.run(
                [
                    sys.executable, "-B", "-m", "runtwice", "audit",
                    "--run", f'"{sys.executable}" driver.py', "--cwd", td,
                    "--receipt", str(path), "--determinism-check", "--min-seeds", "10",
                    "--require-faults", "--require-fault-site", "disk.write", "--json",
                ],
                capture_output=True, text=True, check=False, timeout=20,
            )
            self.assertEqual(proc.returncode, expected_code, proc.stdout + proc.stderr)
            report = json.loads(proc.stdout)
            self.assertEqual(report["verdict"], verdict, report)
            self.assertEqual(report["receipt"], first)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), first)
            self.assertEqual(report["audit"]["receipt"], first)
            self.assertIs(report["determinism_verified"], verdict == "pass")
            if verdict == "pass":
                self.assertNotIn("failed_run", report)
            elif first == VALID:
                self.assertEqual(report["failed_run"], 2)
                self.assertIn("run 2", report["reason"])
                self.assertEqual(report["audit"]["verdict"], "pass")
            else:
                self.assertEqual(report["failed_run"], 1)
                self.assertNotIn("second_audit", report)
                self.assertTrue((root / "second.json").exists())
            return report

    def test_both_audits_pass_and_traces_match(self):
        report = self.check_pair(VALID, 0, "pass")
        self.assertEqual(report["second_audit"], report["audit"])

    def test_matching_traces_cannot_replace_second_run_checks(self):
        for change, error in (
            ({"oracle_checks": 0}, "oracle_checks"),
            ({"sut_calls": 0}, "sut_calls"),
            ({"executed_seeds": 9, "passed_seeds": 9}, "min_seeds"),
            ({"passed_seeds": 9}, "counter_inconsistency"),
            ({"total_faults": 0}, "no_faults_injected"),
            ({"fault_sites": {}}, "required_fault_site_unhit"),
            ({"anti_false_green_error": "no coverage"}, "no coverage"),
            ({"sample_trace_hashes": {}}, "missing_trace_hash"),
        ):
            with self.subTest(change=change):
                second = {**VALID, **change}
                report = self.check_pair(second, 2, "false_green_rejected")
                self.assertEqual(report["second_audit"]["receipt"], second)
                self.assertEqual(report["gate_errors"], report["second_audit"]["gate_errors"])
                self.assertIn(error, report["reason"])
                self.assertNotIn("hash_diffs", report)

    def test_schema_and_reported_failure_precede_trace_comparison(self):
        bad = {**VALID, "sample_trace_hashes": {"7": "different"}}
        invalid = self.check_pair({**bad, "oracle_checks": True}, 2, "invalid")
        self.assertIn("oracle_checks", invalid["reason"])
        failure = self.check_pair({**bad, "passed_seeds": 9, "failed_seeds": 1}, 1, "fail")
        self.assertIn("failed_seeds", failure["reason"])
        self.assertNotIn("hash_diffs", failure)

    def test_valid_but_different_traces_keep_both_audits(self):
        for traces in ({"7": "different"}, {"8": "abc"}):
            with self.subTest(traces=traces):
                report = self.check_pair({**VALID, "sample_trace_hashes": traces}, 1, "nondeterministic")
                self.assertEqual(report["second_audit"]["verdict"], "pass")
                self.assertIn("seed 7", report["hash_diffs"][0])

    def test_first_run_rejection_stops_before_second_command(self):
        self.check_pair(VALID, 2, "false_green_rejected", first={**VALID, "oracle_checks": 0})

    def test_missing_or_unreadable_second_receipt_preserves_exit_code(self):
        for raw in (None, '{"oracle_checks": 4, "oracle_checks": 2}'):
            with self.subTest(raw=raw):
                report = self.check_pair(raw, 1, "nondeterministic")
                self.assertIn("missing/invalid receipt", report["reason"])
                self.assertNotIn("second_audit", report)

    def test_run_cli_honors_explicit_trace_requirement(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "driver.py").write_text(DRIVER, encoding="utf-8")
            receipt = dict(VALID)
            del receipt["sample_trace_hashes"]
            (root / "first.json").write_text(json.dumps(receipt), encoding="utf-8")
            proc = subprocess.run(
                [
                    sys.executable, "-B", "-m", "runtwice", "audit",
                    "--run", f'"{sys.executable}" driver.py', "--cwd", td, "--require-trace-hash", "--json",
                ],
                capture_output=True, text=True, check=False, timeout=20,
            )
            self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
            self.assertIn("missing_trace_hash", json.loads(proc.stdout)["reason"])

    def test_single_run_can_require_a_trace_without_comparing(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "driver.py").write_text(DRIVER, encoding="utf-8")
            for traces, required, verdict in (
                ({}, False, "pass"),
                ({}, True, "false_green_rejected"),
                ({"7": " "}, True, "false_green_rejected"),
                ({"7": "abc"}, True, "pass"),
            ):
                with self.subTest(traces=traces, required=required):
                    rec = {**VALID, "sample_trace_hashes": traces}
                    (root / "first.json").write_text(json.dumps(rec), encoding="utf-8")
                    report = run_dst(f'"{sys.executable}" driver.py', cwd=td, require_trace_hash=required)
                    self.assertEqual(report["verdict"], verdict, report)
                    self.assertFalse(report.get("determinism_verified"))
                    self.assertNotIn("second_audit", report)
