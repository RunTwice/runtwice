"""Verify the runnable teaching examples work end-to-end."""

import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


class ExamplesTests(unittest.TestCase):
    def test_sqlite_pagination_matches_the_bounded_model(self):
        proc = subprocess.run(
            [sys.executable, "-B", "examples/05-pagination/demo.py"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("360 inputs per filter", proc.stdout)
        self.assertIn("size=1 pages=[[2], []]", proc.stdout)
        self.assertIn("size=1 pages=[[2], [1], []]", proc.stdout)
        self.assertIn("EXAMPLE_05_OK", proc.stdout)

    def test_example_01_catch_a_real_bug(self):
        proc = subprocess.run(
            ["bash", str(REPO_ROOT / "examples/01-catch-a-real-bug/run.sh")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("EXAMPLE_01_OK", proc.stdout)

    def test_example_02_reject_a_false_green(self):
        proc = subprocess.run(
            ["bash", str(REPO_ROOT / "examples/02-reject-a-false-green/run.sh")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("EXAMPLE_02_OK", proc.stdout)


if __name__ == "__main__":
    unittest.main()
