"""Keep the shortest failed order as a direct SQLite regression test."""

import runpy
import subprocess
import sys
import unittest
from pathlib import Path


DEMO = Path(__file__).resolve().parents[1] / "examples/04-retry-after-commit/demo.py"
example = runpy.run_path(str(DEMO))
replay = example["replay"]


class RetryExampleTests(unittest.TestCase):
    def test_model_covers_every_disconnect_boundary(self):
        for split in (True, False):
            with self.subTest(split=split):
                cases = dict(example["model"](split))
                self.assertEqual(set(cases), {None, "lookup", "debit", "record", "commit"})
                failed = {point for point, result in cases.items() if result.final != (1, 1)}
                self.assertEqual(failed, {"debit", "record"} if split else set())

    def test_disconnect_after_debit_deducts_exactly_once_with_atomic_write(self):
        # Fixed expectations independent of the model and its search order.
        broken = replay(split=True, interrupt_at="debit")
        fixed = replay(split=False, interrupt_at="debit")
        for result in (broken, fixed):
            self.assertEqual(result.trace, ("lookup", "debit", "disconnect", "lookup", "debit", "record", "commit"))
        self.assertEqual(broken.reopened, (1, 0))
        self.assertEqual(broken.final, (0, 1))
        self.assertEqual(fixed.reopened, (2, 0))
        self.assertEqual(fixed.final, (1, 1))

    def test_normal_completion_and_lost_reply_after_commit(self):
        for split in (True, False):
            with self.subTest(split=split):
                normal = replay(split, None)
                self.assertNotIn("disconnect", normal.trace)
                self.assertEqual(normal.final, (1, 1))
                lost = replay(split, "commit")
                self.assertEqual(lost.trace[-3:], ("commit", "disconnect", "reuse"))
                self.assertEqual(lost.reopened, (1, 1))
                self.assertEqual(lost.final, (1, 1))

    def test_unreached_interruption_is_rejected(self):
        with self.assertRaisesRegex(RuntimeError, "never reached"):
            replay(split=True, interrupt_at="unknown")

    def test_demo_confirms_all_model_traces(self):
        proc = subprocess.run(
            [sys.executable, "-B", str(DEMO)], capture_output=True, text=True, timeout=15, check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("Shortest failing model trace: lookup -> debit -> disconnect", proc.stdout)
        self.assertEqual(proc.stdout.splitlines()[-1], "EXAMPLE_04_OK")
