"""Self-dogfooding checks proving `runtwice run patches` rejects weak tests and broken patches."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

from runtwice.mutate import run_semantic_patches

REPO_ROOT = Path(__file__).resolve().parent.parent


class DogfoodTests(unittest.TestCase):
    def _write_patches(self, tmpdir: str, patches: list[dict]) -> Path:
        path = Path(tmpdir) / "patches.json"
        path.write_text(json.dumps({"patches": patches}), encoding="utf-8")
        return path

    def test_oracle_faults_killed_by_real_tests(self):
        patches = [
            {
                "id": "oracle-near-strict-lt",
                "file": "runtwice/oracle.py",
                "description": "Reject boundary equality in near oracle",
                "find": "return _result(distance <= tolerance, \"absolute difference exceeds abs_tol\")",
                "replace": "return _result(distance < tolerance, \"absolute difference exceeds abs_tol\")",
            },
            {
                "id": "oracle-bag-ignores-counts",
                "file": "runtwice/oracle.py",
                "description": "Ignore duplicate counts in bag oracle",
                "find": "return _result(Counter(target[1]) == Counter(actual[1]),",
                "replace": "return _result(set(target[1]) == set(actual[1]),",
            },
        ]
        with tempfile.TemporaryDirectory(prefix="runtwice_dogfood_") as td:
            pfile = self._write_patches(td, patches)
            report = run_semantic_patches(
                REPO_ROOT,
                pfile,
                f"{sys.executable} -B -m unittest tests.test_oracle",
                budget_s=30.0,
                per_test_timeout_s=15.0,
            )
        self.assertEqual(report["verdict"], "pass", report)
        self.assertEqual(report["killed"], 2, report)
        self.assertEqual(report["survived"], 0, report)
        self.assertEqual(report["compile_errors"], 0, report)

    def test_weak_noop_test_is_rejected_as_survived(self):
        patches = [
            {
                "id": "oracle-near-strict-lt",
                "file": "runtwice/oracle.py",
                "description": "Reject boundary equality in near oracle",
                "find": "return _result(distance <= tolerance, \"absolute difference exceeds abs_tol\")",
                "replace": "return _result(distance < tolerance, \"absolute difference exceeds abs_tol\")",
            },
        ]
        with tempfile.TemporaryDirectory(prefix="runtwice_dogfood_weak_") as td:
            pfile = self._write_patches(td, patches)
            report = run_semantic_patches(
                REPO_ROOT,
                pfile,
                f'{sys.executable} -c "pass"',
                budget_s=30.0,
                per_test_timeout_s=15.0,
            )
        self.assertEqual(report["verdict"], "fail", report)
        self.assertEqual(report["survived"], 1, report)
        self.assertEqual(report["killed"], 0, report)

    def test_syntax_error_patch_is_isolated_not_killed(self):
        patches = [
            {
                "id": "oracle-broken-syntax",
                "file": "runtwice/oracle.py",
                "description": "Broken syntax must not be counted as killed",
                "find": "return _result(distance <= tolerance, \"absolute difference exceeds abs_tol\")",
                "replace": "return _result(distance <= ,",
            },
        ]
        with tempfile.TemporaryDirectory(prefix="runtwice_dogfood_syn_") as td:
            pfile = self._write_patches(td, patches)
            report = run_semantic_patches(
                REPO_ROOT,
                pfile,
                f"{sys.executable} -B -m unittest tests.test_oracle",
                budget_s=30.0,
                per_test_timeout_s=15.0,
            )
        self.assertEqual(report["verdict"], "inconclusive", report)
        self.assertEqual(report["compile_errors"], 1, report)
        self.assertEqual(report["killed"], 0, report)
