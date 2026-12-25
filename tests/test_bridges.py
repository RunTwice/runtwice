import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

from runtwice import __main__ as cli
from runtwice.bridges import run_go_fuzz, run_hypothesis, slice_hypothesis_output
from runtwice.identity import directory as dir_hash
from runtwice.mutate import run_targeted_mutation


def invoke(*args):
    with patch.object(sys, "argv", ["runtwice", *args]), \
         patch.object(sys, "stdout", new_callable=io.StringIO) as out:
        code = cli.main()
        return code, out.getvalue()


class MutateBridgeTests(unittest.TestCase):
    def test_mutate_detects_survived_mutant_without_touching_workspace(self):
        py = sys.executable
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "calc.py").write_text(
                "def is_adult(age):\n"
                "    return age >= 18\n",
                encoding="utf-8",
            )
            # Weak test: never tests boundary age == 18!
            (root / "test_calc.py").write_text(
                "import unittest\n"
                "from calc import is_adult\n"
                "class T(unittest.TestCase):\n"
                "    def test_basic(self):\n"
                "        self.assertTrue(is_adult(25))\n"
                "        self.assertFalse(is_adult(10))\n"
                "if __name__ == '__main__': unittest.main()\n",
                encoding="utf-8",
            )
            before_digest = dir_hash(root)
            code, out = invoke(
                "run", "mutate",
                "--root", str(root),
                "--target", "calc.py",
                "--lines", "1-2",
                "--test-cmd", f"{py} -B -m unittest test_calc.py",
                "--json",
            )
            after_digest = dir_hash(root)
            self.assertEqual(before_digest, after_digest)
            data = json.loads(out)
            self.assertEqual(code, 1)
            self.assertEqual(data["verdict"], "fail")
            self.assertGreaterEqual(data["survived"], 1)
            self.assertTrue(any(">=" in m["change"] for m in data["survived_mutants"]))

            # Strengthen test to cover boundary age == 18 -> all killed (pass)
            (root / "test_calc.py").write_text(
                "import unittest\n"
                "from calc import is_adult\n"
                "class T(unittest.TestCase):\n"
                "    def test_boundary(self):\n"
                "        self.assertTrue(is_adult(18))\n"
                "        self.assertFalse(is_adult(17))\n"
                "if __name__ == '__main__': unittest.main()\n",
                encoding="utf-8",
            )
            code, out = invoke(
                "run", "mutate",
                "--root", str(root),
                "--target", "calc.py",
                "--lines", "1-2",
                "--test-cmd", f"{py} -B -m unittest test_calc.py",
                "--json",
            )
            data = json.loads(out)
            self.assertEqual(code, 0)
            self.assertEqual(data["verdict"], "pass")
            self.assertEqual(data["survived"], 0)
            self.assertGreaterEqual(data["killed"], 1)

    def test_mutate_baseline_failure_is_invalid(self):
        py = sys.executable
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "m.py").write_text("def f(x): return x == 1\n", encoding="utf-8")
            rep = run_targeted_mutation(root, "m.py", f"{py} -c 'raise SystemExit(1)'")
            self.assertEqual(rep["verdict"], "invalid")


class GoFuzzBridgeTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("go"), "go not installed")
    def test_go_fuzz_finds_and_slices_failing_corpus(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "go.mod").write_text("module rtprobe\ngo 1.22\n", encoding="utf-8")
            (root / "parse_test.go").write_text(
                'package rtprobe\n'
                'import "testing"\n'
                'func FuzzPrefix(f *testing.F) {\n'
                '    f.Add("ok")\n'
                '    f.Fuzz(func(t *testing.T, s string) {\n'
                '        if len(s) >= 2 && s[0] == \'!\' && s[1] == \'!\' {\n'
                '            t.Fatalf("boom on %q", s)\n'
                '        }\n'
                '    })\n'
                '}\n',
                encoding="utf-8",
            )
            code, out = invoke("run", "go-fuzz", "FuzzPrefix", "--cwd", str(root), "--budget", "3", "--json")
            data = json.loads(out)
            self.assertEqual(code, 1, data)
            self.assertEqual(data["verdict"], "fail")
            self.assertTrue(data["corpus_file"])
            self.assertIn("go test fuzz v1", data["failing_input"])
            self.assertIn("FuzzPrefix/", data["replay_command"])

    @unittest.skipUnless(shutil.which("go"), "go not installed")
    def test_go_fuzz_no_violation_and_unmatched_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "go.mod").write_text("module rtsafe\ngo 1.22\n", encoding="utf-8")
            (root / "safe_test.go").write_text(
                'package rtsafe\n'
                'import "testing"\n'
                'func FuzzSafe(f *testing.F) {\n'
                '    f.Add(1)\n'
                '    f.Fuzz(func(t *testing.T, n int) {\n'
                '        if n - n != 0 { t.Fatal("impossible") }\n'
                '    })\n'
                '}\n',
                encoding="utf-8",
            )
            rep = run_go_fuzz(root, "FuzzSafe", budget_s=1)
            self.assertEqual(rep["verdict"], "no_violation_found", rep)
            self.assertGreater(rep["executions"], 0)

            missing = run_go_fuzz(root, "FuzzDoesNotExist", budget_s=1)
            self.assertEqual(missing["verdict"], "inconclusive", missing)


class HypothesisBridgeTests(unittest.TestCase):
    def test_slice_hypothesis_output(self):
        sample = (
            "Traceback (most recent call last):\n"
            "  File \"test.py\", line 10, in test_x\n"
            "    assert decode(encode(x)) == x\n"
            "AssertionError: mismatch\n"
            "Falsifying example: test_x(\n"
            "    x=[0, -1],\n"
            ")\n"
            "You can reproduce this example by temporarily adding @reproduce_failure('6.100.0', b'AAA') as a decorator\n"
        )
        sliced = slice_hypothesis_output(sample)
        self.assertIn("Falsifying example:", sliced["falsifying_example"])
        self.assertIn("x=[0, -1]", sliced["falsifying_example"])
        self.assertIn("@reproduce_failure", sliced["reproduce_decorator"])
        self.assertEqual(sliced["error_summary"], "AssertionError: mismatch")

    def test_hypothesis_bridge_with_stub_module_counts_and_slices(self):
        # Provide a tiny fake hypothesis package in temp PYTHONPATH to test runner counting & slicing deterministically
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pkg = root / "hypothesis"
            pkg.mkdir()
            (pkg / "__init__.py").write_text(
                "from . import core\n"
                "given = core.given\n",
                encoding="utf-8",
            )
            (pkg / "core.py").write_text(
                "def given(*args, **kwargs):\n"
                "    def deco(fn):\n"
                "        def wrapped(*a, **kw):\n"
                "            for v in (1, 2, 3):\n"
                "                try:\n"
                "                    fn(*a, v, **kw)\n"
                "                except AssertionError:\n"
                "                    print(f'Falsifying example: {fn.__name__}(x={v})')\n"
                "                    raise\n"
                "        wrapped.is_hypothesis_test = True\n"
                "        return wrapped\n"
                "    return deco\n",
                encoding="utf-8",
            )

            # 1. Passing property -> no_violation_found with examples_run == 3
            (root / "ok_prop.py").write_text(
                "import hypothesis\n"
                "@hypothesis.given('int')\n"
                "def check(x): assert x > 0\n"
                "check()\n",
                encoding="utf-8",
            )
            rep_ok = run_hypothesis(root, "ok_prop.py", mode="script")
            self.assertEqual(rep_ok["verdict"], "no_violation_found", rep_ok)
            self.assertEqual(rep_ok["examples_run"], 3)

            # 2. Failing property -> fail with sliced Falsifying example
            (root / "bad_prop.py").write_text(
                "import hypothesis\n"
                "@hypothesis.given('int')\n"
                "def check(x): assert x < 2, 'too big'\n"
                "check()\n",
                encoding="utf-8",
            )
            rep_bad = run_hypothesis(root, "bad_prop.py", mode="script")
            self.assertEqual(rep_bad["verdict"], "fail", rep_bad)
            self.assertIn("x=2", rep_bad["falsifying_example"])

            # 3. Zero @given executed -> inconclusive
            (root / "empty_prop.py").write_text("print('did nothing')\n", encoding="utf-8")
            rep_empty = run_hypothesis(root, "empty_prop.py", mode="script")
            self.assertEqual(rep_empty["verdict"], "inconclusive", rep_empty)
            self.assertEqual(rep_empty["examples_run"], 0)
