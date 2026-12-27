"""Exercise the offline scorer without calling any model or benchmark runner."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from benchmarks.score import CASES, score


class ScoreTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "paired.jsonl"
        self.cases = json.loads(CASES.read_text(encoding="utf-8"))

    def rows(self, limit=None):
        return [
            {
                "id": case["id"],
                "arm": arm,
                "model": "offline",
                "time_limit": 120,
                "ran": True,
                "valid": True,
                "status": "SUCCESS",
                "prompt_hash": "prompt",
                "native_hash": case["id"],
                "cli_verdict": case["outcome"] if arm == "C" else None,
                "decision": case["expected"],
                "observation": "evidence",
                "limit": "scope",
                "elapsed_s": i + 1,
                "usage": {"total_tokens": 3, "cache_read_tokens": 100},
            }
            for i, case in enumerate(self.cases[:limit])
            for arm in "ABC"
        ]

    def write_rows(self, rows):
        self.path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")

    def test_complete_unordered_run_and_error_definitions(self):
        rows = self.rows()
        rows[0]["decision"] = "accept"  # rejected claim
        rows[6]["decision"] = "accept"  # insufficient evidence
        rows[4]["decision"] = "reject"  # positive control
        rows[8]["decision"] = "reject"  # wrong, but not a false rejection
        self.write_rows(reversed(rows))
        report = score(self.path)
        self.assertEqual(report["slots"], 30)
        self.assertEqual(report["native_matched"], 10)
        self.assertEqual(report["cli_matched"], 10)
        self.assertEqual(report["issues"], [])
        a, b, c = (report["arms"][arm] for arm in "ABC")
        self.assertEqual((a["correct"], a["false_accept"], a["unknown"]), (8, 2, 3))
        self.assertEqual((b["correct"], b["false_reject"]), (9, 1))
        self.assertEqual((c["correct"], c["false_reject"]), (9, 0))
        self.assertEqual(a["median_elapsed_s"], 5.5)
        self.assertEqual(a["reported_total_tokens"], 30)

    def test_missing_evidence_is_never_an_unknown_answer(self):
        rows = self.rows(3)
        for row in rows[::3]:
            row.update(valid=False, decision=None, usage={})
        rows[0].update(ran=False, error="no command record")
        rows[3].update(ran=False, status=None, error="TimeoutExpired")
        rows[6].update(error="response schema or ticket mismatch")
        rows[1].pop("elapsed_s")
        rows[4].pop("usage")
        rows[7].pop("limit")
        self.write_rows(rows)
        report = score(self.path, limit=3)
        a, b = report["arms"]["A"], report["arms"]["B"]
        self.assertEqual((a["missing_record"], a["model_errors"], a["invalid_response"]), (1, 1, 1))
        self.assertEqual((a["unknown"], a["correct"], a["valid"]), (0, 0, 0))
        self.assertEqual(a["accuracy_valid"], {"numerator": 0, "denominator": 0})
        self.assertEqual(a["accuracy_total"], {"numerator": 0, "denominator": 3})
        self.assertIsNone(a["reported_total_tokens"])
        self.assertEqual((b["token_rows"], b["reported_total_tokens"]), (2, 6))
        self.assertEqual((b["elapsed_rows"], b["median_elapsed_s"]), (2, 2.5))
        self.assertEqual((b["accuracy_valid"]["denominator"], b["accuracy_total"]["denominator"]), (2, 3))
        self.assertIn("usage.total_tokens", str(report["issues"]))
        self.assertIsNone(report["comparisons"][2]["decisions"]["B"])

    def test_native_drift_and_cli_mismatch_reported_separately(self):
        rows = self.rows(2)
        rows[0]["native_hash"] = "different"
        rows[2]["cli_verdict"] = "unexpected"
        rows[4].pop("native_hash")
        rows[5].pop("cli_verdict")
        self.write_rows(rows)
        report = score(self.path, limit=2)
        self.assertEqual((report["native_matched"], report["cli_matched"]), (0, 0))
        self.assertEqual([c["native_match"] for c in report["comparisons"]], [False, None])
        self.assertEqual(len(report["issues"]), 4)
        self.assertEqual(report["arms"]["C"]["correct"], 2)

    def test_reject_invalid_or_mixed_slots(self):
        rows = self.rows(1)
        for name, invalid in (
            ("duplicate", rows + rows[:1]),
            ("missing", rows[1:]),
            ("unexpected", rows + [self.rows(2)[-1]]),
            ("model", rows[:2] + [dict(rows[2], model="other")]),
            ("time_limit", rows[:2] + [dict(rows[2], time_limit=121)]),
            ("valid", rows[:2] + [dict(rows[2], valid="true")]),
        ):
            with self.subTest(reason=name):
                self.write_rows(invalid)
                with self.assertRaisesRegex(ValueError, name):
                    score(self.path, limit=1)

    def test_cli_finds_cases_outside_checkout(self):
        self.write_rows(self.rows(1))
        proc = subprocess.run(
            [sys.executable, "-B", str(CASES.with_name("score.py")), self.path.name, "--limit", "1"],
            cwd=self.path.parent,
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout)["slots"], 3)
