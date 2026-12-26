"""Tests for `runtwice patches` semantic fault sandbox."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from runtwice import __version__
from runtwice.patches import _classify_failure, _run_cmd, run_semantic_patches


def _cli(*args: str, stdin_text: str | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", "-m", "runtwice", *args],
        input=stdin_text,
        capture_output=True,
        text=True,
        check=False,
    )


class PatchesSandboxTests(unittest.TestCase):
    def test_hardlink_inode_safety_kill_and_survive(self):
        with tempfile.TemporaryDirectory(prefix="rt_pat_") as td:
            root = Path(td)
            src = root / "calc.py"
            src.write_text("def is_vip(x):\n    return x >= 100\n", encoding="utf-8")
            orig_bytes = src.read_bytes()
            orig_ino = src.stat().st_ino

            (root / "test_ok.py").write_text(
                "import unittest\nfrom calc import is_vip\n"
                "class T(unittest.TestCase):\n"
                "    def test_b(self):\n"
                "        self.assertTrue(is_vip(100))\n"
                "        self.assertFalse(is_vip(99))\n",
                encoding="utf-8",
            )
            (root / "test_weak.py").write_text(
                "import unittest\nfrom calc import is_vip\n"
                "class T(unittest.TestCase):\n"
                "    def test_h(self):\n"
                "        self.assertTrue(is_vip(200))\n",
                encoding="utf-8",
            )
            pfile = root / "faults.json"
            pfile.write_text(json.dumps([
                {"id": "off-by-one", "file": "calc.py", "find": ">= 100", "replace": "> 100"}
            ]), encoding="utf-8")

            r_kill = run_semantic_patches(root, pfile, f"{sys.executable} -B -m unittest test_ok")
            self.assertEqual(r_kill["verdict"], "pass", r_kill)
            self.assertEqual(r_kill["killed"], 1)

            r_surv = run_semantic_patches(root, pfile, f"{sys.executable} -B -m unittest test_weak")
            self.assertEqual(r_surv["verdict"], "fail", r_surv)
            self.assertEqual(r_surv["survived"], 1)

            # Original file & inode untouched!
            self.assertEqual(src.read_bytes(), orig_bytes)
            self.assertEqual(src.stat().st_ino, orig_ino)

    def test_compile_error_is_never_counted_as_killed(self):
        with tempfile.TemporaryDirectory(prefix="rt_ce_") as td:
            root = Path(td)
            (root / "mod.py").write_text("def f(x):\n    return x + 1\n", encoding="utf-8")
            (root / "test_mod.py").write_text(
                "import unittest\nfrom mod import f\n"
                "class T(unittest.TestCase):\n"
                "    def test_f(self): self.assertEqual(f(1), 2)\n",
                encoding="utf-8",
            )
            pfile = root / "bad.json"
            pfile.write_text(json.dumps([
                {"id": "syntax-err", "file": "mod.py", "find": "return x + 1", "replace": "return x +"}
            ]), encoding="utf-8")

            res = run_semantic_patches(root, pfile, f"{sys.executable} -B -m unittest test_mod")
            self.assertEqual(res["verdict"], "inconclusive", res)
            self.assertEqual(res["compile_errors"], 1)
            self.assertEqual(res["killed"], 0)

            res_b = run_semantic_patches(
                root,
                pfile,
                f"{sys.executable} -B -m unittest test_mod",
                build_cmd=f"{sys.executable} -m py_compile mod.py",
            )
            self.assertEqual(res_b["verdict"], "inconclusive", res_b)
            self.assertEqual(res_b["compile_errors"], 1)
            self.assertEqual(res_b["killed"], 0)

    def test_classify_failure_and_auto_goflags(self):
        go_out = (
            "--- FAIL: TestOverflow (0.00s)\n"
            "    page_test.go:42: got -1, want 100\n"
            "FAIL\n"
        )
        st, detail = _classify_failure(go_out, "", 1)
        self.assertEqual(st, "fail")
        self.assertIn("TestOverflow", detail)
        self.assertIn("page_test.go:42", detail)

        vcs_err = "error obtaining VCS status: exit status 128\n\tUse -buildvcs=false to disable VCS stamping."
        st2, d2 = _classify_failure("", vcs_err, 1)
        self.assertEqual(st2, "compile_error")
        self.assertIn("error obtaining VCS status:", d2)

        with tempfile.TemporaryDirectory() as td:
            status, _sec, out = _run_cmd(
                f"{sys.executable} -c \"import os; print(os.environ.get('GOFLAGS','')); raise SystemExit(1)\"",
                Path(td),
                5.0,
            )
            self.assertEqual(status, "fail")
            self.assertIn("-buildvcs=false", out)

    def test_invalid_inputs_and_cli_version_help(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "a.py").write_text("x = 1\nx = 1\n", encoding="utf-8")
            pfile = root / "dup.json"
            pfile.write_text(json.dumps([{"id": "d", "file": "a.py", "find": "x = 1", "replace": "x = 2"}]), encoding="utf-8")
            res = run_semantic_patches(root, pfile, f'{sys.executable} -c "pass"')
            self.assertEqual(res["verdict"], "invalid")
            self.assertIn("matched 2 time", res["reason"])

        for flag in ("-V", "--version"):
            vp = _cli(flag)
            self.assertEqual(vp.returncode, 0, vp.stderr)
            self.assertEqual(vp.stdout.strip(), f"runtwice {__version__}")

        hp = _cli("patches", "--help")
        self.assertEqual(hp.returncode, 0)
        self.assertIn("compile_error", hp.stdout)
        self.assertIn('"find"', hp.stdout)


if __name__ == "__main__":
    unittest.main()
