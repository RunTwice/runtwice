"""A batch can only pass if every requested mutation has a test failure."""

import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

from runtwice import __main__ as cli
from runtwice import patches


class PatchVerdictTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "value.py").write_text("value = 1\n", encoding="utf-8")
        self.source = self.root / "patches.json"
        self.source.write_text(json.dumps([
            {"id": name, "file": "value.py", "find": "= 1", "replace": f"= {n}"}
            for name, n in (("first", 2), ("second", 3))
        ]), encoding="utf-8")

    def run_batch(self, *outcomes, expected_rc, ticks=None):
        commands = [("pass", 0.01, "")]  # unmodified baseline
        commands.extend((status, 0.01, status) for status in outcomes)
        output = io.StringIO()
        with (
            patch.object(patches, "_run_cmd", side_effect=commands) as run,
            patch.object(patches.time, "perf_counter", side_effect=ticks, return_value=0),
            redirect_stdout(output),
        ):
            rc = cli.main(["patches", str(self.source), "--root", str(self.root), "--test-cmd", "test", "--json"])
        report = json.loads(output.getvalue())
        self.assertEqual(rc, expected_rc, report)
        self.assertEqual(run.call_count, len(commands))
        self.assertEqual(report["tested"], len(outcomes))
        self.assertEqual(report["tested"] + len(report["untested_ids"]), report["total_patches"])
        return report

    def test_only_a_complete_batch_of_kills_passes(self):
        full = self.run_batch("fail", "fail", expected_rc=0)
        self.assertEqual(full["verdict"], "pass")
        self.assertEqual(full["killed"], 2)
        for status, key in (("timeout", "timeout"), ("compile_error", "compile_errors"), ("unattributed", "unattributed")):
            with self.subTest(status=status):
                partial = self.run_batch("fail", status, expected_rc=2)
                self.assertEqual(partial["verdict"], "inconclusive")
                self.assertEqual(partial[key], 1)
                self.assertEqual(partial["killed"], 1)
                self.assertEqual(partial["results"][1]["outcome"], status)
                self.assertFalse(partial["budget_stopped"])
                self.assertEqual(partial["untested_ids"], [])

    def test_budget_expires_before_first_or_second_patch(self):
        # Clock reads at start, before each patch, and when building the report.
        none = self.run_batch(expected_rc=2, ticks=[0, 60, 61])
        self.assertEqual(none["verdict"], "inconclusive")
        self.assertEqual(none["untested_ids"], ["first", "second"])
        partial = self.run_batch("fail", expected_rc=2, ticks=[0, 1, 60, 61])
        self.assertEqual(partial["verdict"], "inconclusive")
        self.assertTrue(partial["budget_stopped"])
        self.assertEqual(partial["untested_ids"], ["second"])

    def test_survivor_takes_precedence_over_missing_evidence(self):
        for status in ("timeout", "unattributed", "compile_error"):
            with self.subTest(status=status):
                report = self.run_batch(status, "pass", expected_rc=1)
                self.assertEqual(report["verdict"], "fail")
                self.assertEqual(report["survived"], 1)
        stopped = self.run_batch("pass", expected_rc=1, ticks=[0, 1, 60, 61])
        self.assertEqual(stopped["verdict"], "fail")
        self.assertEqual(stopped["untested_ids"], ["second"])

    def test_runner_failure_after_a_passing_baseline_is_not_a_kill(self):
        (self.root / "runner.py").write_text(
            "from value import value\n"
            "if value != 1:\n"
            "    raise SystemExit('runner lost connection')\n",
            encoding="utf-8",
        )
        report = patches.run_semantic_patches(self.root, self.source, f'"{sys.executable}" -B runner.py')
        self.assertEqual(report["verdict"], "inconclusive", report)
        self.assertEqual(report["unattributed"], 2)
        self.assertEqual(report["killed"], 0)
        self.assertIn("runner lost connection", report["results"][0]["detail"])


class CommandEvidenceTests(unittest.TestCase):
    def test_supported_failure_formats_and_ambiguous_errors(self):
        for marker in (
            "FAIL: test_name (example.Case.test_name)",
            "AssertionError: expected 90",
            "FAILED tests/test_price.py::test_vip - assert 100 == 90",
            "--- FAIL: TestBoundary (0.00s)",
            "test pricing::boundary ... FAILED",
            "\x1b[31m×\x1b[0m applies discount",
            "[  FAILED  ] Pricing.Boundary (0 ms)",
        ):
            with self.subTest(marker=marker):
                self.assertEqual(patches._classify_failure(marker, "", 1)[0], "fail")
        for message in ("", "runner lost connection", "FAILED build job", "ERROR: setUpClass (example.Case)"):
            with self.subTest(message=message):
                status, detail = patches._classify_failure("", message, 3)
                self.assertEqual(status, "unattributed")
                self.assertIn("exit 3", detail)
        status, _ = patches._classify_failure("FAILED a.py::test_name", "SyntaxError: invalid syntax", 1)
        self.assertEqual(status, "compile_error")

    def test_windows_timeout_stops_shell_and_children(self):
        proc = Mock(pid=321)
        proc.communicate.side_effect = [subprocess.TimeoutExpired("test", 1), ("", "")]
        with (
            patch.object(patches.sys, "platform", "win32"),
            patch.object(patches.subprocess, "Popen", return_value=proc),
            patch.object(patches.subprocess, "run") as stop,
        ):
            outcome, _, _ = patches._run_cmd("test", Path.cwd(), 1.0)
        self.assertEqual(outcome, "timeout")
        self.assertEqual(stop.call_args.args[0], ["taskkill.exe", "/T", "/F", "/PID", "321"])
        self.assertEqual(proc.communicate.call_count, 2)


if __name__ == "__main__":
    unittest.main()
