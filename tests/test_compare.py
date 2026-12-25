import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from runtwice import __main__ as cli
from runtwice.compare import compare_commands


def invoke(*args):
    with patch.object(sys, "argv", ["runtwice", *args]), \
         patch.object(sys, "stdout", new_callable=io.StringIO) as out:
        code = cli.main()
        return code, out.getvalue()


class CompareTests(unittest.TestCase):
    def test_aa_within_budget_and_regression(self):
        py = sys.executable
        same_cmd = f"{py} -c 'import time; time.sleep(0.01)'"
        slow_cmd = f"{py} -c 'import time; time.sleep(0.025)'"

        # A/A within budget
        code, out = invoke(
            "compare", "--before", same_cmd, "--after", same_cmd,
            "--rounds", "8", "--warmup", "1", "--budget-pct", "25", "--json",
        )
        data = json.loads(out)
        self.assertEqual(code, 0, data)
        self.assertEqual(data["verdict"], "within_budget")
        self.assertEqual(len(data["samples"]), 8)

        # Clear regression (+150% vs +10% budget)
        code, out = invoke(
            "compare", "--before", same_cmd, "--after", slow_cmd,
            "--rounds", "8", "--warmup", "1", "--budget-pct", "10", "--json",
        )
        data = json.loads(out)
        self.assertEqual(code, 1, data)
        self.assertEqual(data["verdict"], "regression")
        self.assertGreater(data["ci95_pct"][0], 10.0)

    def test_inconclusive_on_insufficient_rounds_and_p95(self):
        py = sys.executable
        cmd = f"{py} -c 'pass'"
        rep = compare_commands(cmd, cmd, rounds=4, warmup=0, budget_pct=10.0)
        self.assertEqual(rep["verdict"], "inconclusive")
        self.assertIsNone(rep["ci95_pct"])

        rep_p95 = compare_commands(cmd, cmd, rounds=10, warmup=0, budget_pct=10.0, metric="p95")
        self.assertEqual(rep_p95["verdict"], "inconclusive")

    def test_inconclusive_when_ci_straddles_budget(self):
        # Deterministic mocked durations: before=10ms, after alternates 9ms and 13ms -> mean +10%, CI straddles +10%
        seq = []
        for _ in range(8):
            seq.extend([(True, 10.0, ""), (True, 9.0, ""), (True, 10.0, ""), (True, 13.0, "")])
        it = iter(seq)

        def fake_run(cmd, cwd, timeout):
            # Side encoded in cmd string
            if "BEFORE" in cmd:
                return (True, 10.0, "")
            fake_run.i += 1
            return (True, 9.0 if fake_run.i % 2 == 0 else 13.0, "")

        fake_run.i = 0
        with patch("runtwice.compare._run_once", side_effect=fake_run):
            rep = compare_commands("BEFORE", "AFTER", rounds=12, warmup=0, budget_pct=10.0, metric="mean")
        self.assertEqual(rep["verdict"], "inconclusive")
        self.assertLessEqual(rep["ci95_pct"][0], 10.0)
        self.assertGreater(rep["ci95_pct"][1], 10.0)

    def test_directory_pair_mode_and_failing_cmd(self):
        py = sys.executable
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "before").mkdir()
            (root / "after").mkdir()
            (root / "before" / "bench.py").write_text("import time; time.sleep(0.01)\n", encoding="utf-8")
            (root / "after" / "bench.py").write_text("import time; time.sleep(0.025)\n", encoding="utf-8")
            code, out = invoke(
                "compare", "--pair", str(root), "--cmd", f"{py} bench.py",
                "--rounds", "6", "--warmup", "1", "--budget-pct", "10", "--json",
            )
            self.assertEqual(code, 1)
            self.assertEqual(json.loads(out)["verdict"], "regression")

            bad = compare_commands(f"{py} -c 'raise SystemExit(1)'", f"{py} -c 'pass'", rounds=6, warmup=1)
            self.assertEqual(bad["verdict"], "invalid")
