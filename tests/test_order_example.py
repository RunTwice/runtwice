"""Exercise the checkout example and its negative controls."""

import io
import runpy
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path


DEMO = Path(__file__).resolve().parents[1] / "examples/03-order-independence/demo.py"


class OrderExampleTests(unittest.TestCase):
    def test_demo_shows_both_counterexamples_and_the_fix(self):
        proc = subprocess.run(
            [sys.executable, "-B", str(DEMO)],
            capture_output=True, text=True, timeout=10, check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("[1, 100] costs 101, but [100, 1] costs 91", proc.stdout)
        self.assertIn("[1, 99] and [99, 1] both cost 100", proc.stdout)
        self.assertIn("91 for [1, 100] and 90 for [1, 99]", proc.stdout)
        self.assertEqual(proc.stdout.splitlines()[-1], "EXAMPLE_03_OK")

    def test_demo_rejects_missing_and_incomplete_controls(self):
        demo = runpy.run_path(str(DEMO))
        broken, fixed = demo["broken"], demo["fixed"]

        def discount_if_any_item_qualifies(cart):
            return sum(cart) - 10 if max(cart) >= 100 else sum(cart)

        # This partial fix is order-independent but still overcharges [1, 99].
        self.assertIsNone(demo["first_swap_failure"](discount_if_any_item_qualifies))
        for before, after in ((fixed, fixed), (broken, broken), (broken, discount_if_any_item_qualifies)):
            with self.subTest(before=before, after=after):
                output = io.StringIO()
                with redirect_stdout(output):
                    self.assertNotEqual(demo["demonstrate"](before, after), 0)
                self.assertNotIn("EXAMPLE_03_OK", output.getvalue())
