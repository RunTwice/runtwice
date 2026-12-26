"""Self-dogfooding checks proving `runtwice patches` rejects weak tests and broken patches."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

from runtwice.patches import run_semantic_patches

REPO_ROOT = Path(__file__).resolve().parent.parent


class DogfoodTests(unittest.TestCase):
    def _write_patches(self, tmpdir: str, patches: list[dict]) -> Path:
        path = Path(tmpdir) / "patches.json"
        path.write_text(json.dumps({"patches": patches}), encoding="utf-8")
        return path

    def test_audit_faults_killed_by_real_tests(self):
        patches = [
            {
                "id": "allow-zero-oracle",
                "file": "runtwice/audit.py",
                "description": "Allow hollow runs with zero oracle checks",
                "find": "if oracle_checks <= 0:",
                "replace": "if oracle_checks < 0:",
            },
            {
                "id": "keep-stale-receipt",
                "file": "runtwice/audit.py",
                "description": "Allow stale receipt.json from prior runs to survive",
                "find": "rec_path.unlink(missing_ok=True)",
                "replace": "pass  # stale receipt kept",
            },
        ]
        with tempfile.TemporaryDirectory(prefix="rt_dogfood_") as td:
            pfile = self._write_patches(td, patches)
            report = run_semantic_patches(
                REPO_ROOT,
                pfile,
                f"{sys.executable} -B -m unittest tests.test_audit",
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
                "id": "allow-zero-oracle",
                "file": "runtwice/audit.py",
                "find": "if oracle_checks <= 0:",
                "replace": "if oracle_checks < 0:",
            },
        ]
        with tempfile.TemporaryDirectory(prefix="rt_dogfood_weak_") as td:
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

    def test_syntax_error_patch_isolated_not_killed(self):
        patches = [
            {
                "id": "syntax-error",
                "file": "runtwice/audit.py",
                "find": "if oracle_checks <= 0:",
                "replace": "if oracle_checks <= :",
            },
        ]
        with tempfile.TemporaryDirectory(prefix="rt_dogfood_syn_") as td:
            pfile = self._write_patches(td, patches)
            report = run_semantic_patches(
                REPO_ROOT,
                pfile,
                f"{sys.executable} -B -m unittest tests.test_audit",
                budget_s=30.0,
                per_test_timeout_s=15.0,
            )
        self.assertEqual(report["verdict"], "inconclusive", report)
        self.assertEqual(report["compile_errors"], 1, report)
        self.assertEqual(report["killed"], 0, report)


if __name__ == "__main__":
    unittest.main()
