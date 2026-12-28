"""Tests for `runtwice patches` semantic fault sandbox."""

import json
import os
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
            self.assertEqual(status, "unattributed")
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


    def test_preserves_real_and_symlinked_node_modules_and_isolates_originals(self):
        with tempfile.TemporaryDirectory(prefix="rt_nm_") as td:
            base = Path(td)
            shared_nm = base / "shared_nm"
            (shared_nm / "helper_pkg").mkdir(parents=True)
            marker = shared_nm / "helper_pkg" / "index.js"
            marker.write_text("module.exports = (x) => x + 1;\n", encoding="utf-8")
            marker_bytes = marker.read_bytes()

            root = base / "repo"
            (root / "web").mkdir(parents=True)
            # 1) External absolute symlink (LangBot style)
            os.symlink(shared_nm, root / "web" / "node_modules")
            # 2) Real nested node_modules dir
            real_nm = root / "node_modules" / "real_pkg"
            real_nm.mkdir(parents=True)
            (real_nm / "mod.py").write_text("VAL = 10\n", encoding="utf-8")

            src = root / "web" / "calc.py"
            src.write_text("def add(x):\n    return x + 1\n", encoding="utf-8")
            orig_bytes = src.read_bytes()
            orig_ino = src.stat().st_ino

            # Test verifies BOTH real node_modules and symlinked web/node_modules are visible,
            # and fails when calc.py is mutated.
            (root / "test_deps.py").write_text(
                "import os, sys, unittest\n"
                "from pathlib import Path\n"
                "sys.path.insert(0, str(Path('web').resolve()))\n"
                "sys.path.insert(0, str(Path('node_modules/real_pkg').resolve()))\n"
                "import calc, mod\n"
                "class T(unittest.TestCase):\n"
                "    def test_all(self):\n"
                "        self.assertTrue(Path('web/node_modules/helper_pkg/index.js').is_file())\n"
                "        self.assertEqual(mod.VAL, 10)\n"
                "        self.assertEqual(calc.add(2), 3)\n",
                encoding="utf-8",
            )
            pfile = root / "p.json"
            pfile.write_text(json.dumps([
                {"id": "sub-one", "file": "web/calc.py", "find": "return x + 1", "replace": "return x - 1"}
            ]), encoding="utf-8")

            res = run_semantic_patches(root, pfile, f"{sys.executable} -B -m unittest test_deps")
            self.assertEqual(res["verdict"], "pass", res)
            self.assertEqual(res["killed"], 1)
            self.assertEqual(src.read_bytes(), orig_bytes)
            self.assertEqual(src.stat().st_ino, orig_ino)
            self.assertEqual(marker.read_bytes(), marker_bytes)

    def test_rewrites_internal_absolute_symlink_into_sandbox(self):
        with tempfile.TemporaryDirectory(prefix="rt_abs_") as td:
            root = Path(td)
            src = root / "calc.py"
            src.write_text("def f(x):\n    return x * 2\n", encoding="utf-8")
            orig_bytes = src.read_bytes()
            orig_ino = src.stat().st_ino
            os.symlink(src.resolve(), root / "alias.py")
            (root / "test_alias.py").write_text(
                "import unittest, alias\n"
                "class T(unittest.TestCase):\n"
                "    def test_f(self): self.assertEqual(alias.f(3), 6)\n",
                encoding="utf-8",
            )
            pfile = root / "p.json"
            pfile.write_text(json.dumps([
                {"id": "wrong-op", "file": "calc.py", "find": "return x * 2", "replace": "return x + 2"}
            ]), encoding="utf-8")
            res = run_semantic_patches(root, pfile, f"{sys.executable} -B -m unittest test_alias")
            self.assertEqual(res["verdict"], "pass", res)
            self.assertEqual(res["killed"], 1)
            self.assertEqual(src.read_bytes(), orig_bytes)
            self.assertEqual(src.stat().st_ino, orig_ino)

    def test_broken_or_cyclic_dep_symlink_returns_invalid_and_cleans_up(self):
        before = set(Path(tempfile.gettempdir()).glob("runtwice-patches-*"))
        with tempfile.TemporaryDirectory(prefix="rt_brk_") as td:
            root = Path(td)
            (root / "web").mkdir()
            (root / "a.py").write_text("x = 1\n", encoding="utf-8")
            os.symlink("/nonexistent/runtwice/missing_nm", root / "web" / "node_modules")
            pfile = root / "p.json"
            pfile.write_text(json.dumps([
                {"id": "p1", "file": "a.py", "find": "x = 1", "replace": "x = 2"}
            ]), encoding="utf-8")
            res = run_semantic_patches(root, pfile, f"{sys.executable} -c 'pass'")
            self.assertEqual(res["verdict"], "invalid", res)
            self.assertIn("web/node_modules", res["reason"])

            # Replace with cyclic symlink
            (root / "web" / "node_modules").unlink()
            os.symlink(root / "web" / "other_link", root / "web" / "node_modules")
            os.symlink(root / "web" / "node_modules", root / "web" / "other_link")
            res2 = run_semantic_patches(root, pfile, f"{sys.executable} -c 'pass'")
            self.assertEqual(res2["verdict"], "invalid", res2)
            self.assertIn("web/node_modules", res2["reason"])
        after = set(Path(tempfile.gettempdir()).glob("runtwice-patches-*"))
        self.assertEqual(after - before, set())

    def test_rejects_patch_into_dep_dir_or_escaping_symlink(self):
        with tempfile.TemporaryDirectory(prefix="rt_esc_") as td:
            base = Path(td)
            outside = base / "outside.py"
            outside.write_text("SECRET = 1\n", encoding="utf-8")
            root = base / "repo"
            (root / "node_modules" / "pkg").mkdir(parents=True)
            (root / "node_modules" / "pkg" / "index.js").write_text("a = 1;\n", encoding="utf-8")
            os.symlink(outside, root / "escape.py")

            p_dep = root / "dep.json"
            p_dep.write_text(json.dumps([
                {"id": "d1", "file": "node_modules/pkg/index.js", "find": "a = 1;", "replace": "a = 2;"}
            ]), encoding="utf-8")
            r_dep = run_semantic_patches(root, p_dep, f"{sys.executable} -c 'pass'")
            self.assertEqual(r_dep["verdict"], "invalid", r_dep)
            self.assertIn("dependency", r_dep["reason"])

            p_esc = root / "esc.json"
            p_esc.write_text(json.dumps([
                {"id": "e1", "file": "escape.py", "find": "SECRET = 1", "replace": "SECRET = 2"}
            ]), encoding="utf-8")
            r_esc = run_semantic_patches(root, p_esc, f"{sys.executable} -c 'pass'")
            self.assertEqual(r_esc["verdict"], "invalid", r_esc)
            self.assertIn("outside root", r_esc["reason"])
            self.assertEqual(outside.read_text(encoding="utf-8"), "SECRET = 1\n")


    def test_check_only_batch_errors_candidates_and_ambiguous(self):
        with tempfile.TemporaryDirectory(prefix="rt_chk_") as td:
            root = Path(td)
            go_file = root / "reader.go"
            go_file.write_text(
                "package r\nfunc f(x int) int {\n\tif x < 0 {\n\t\treturn 0\n\t}\n\tif x < 0 {\n\t\treturn 0\n\t}\n\treturn x + 1\n}\n",
                encoding="utf-8",
            )
            pfile = root / "bad.json"
            pfile.write_text(json.dumps([
                {"id": "ws-miss", "file": "reader.go", "find": "    return x + 1", "replace": "    return x"},
                {"id": "dup-hit", "file": "reader.go", "find": "\tif x < 0 {", "replace": "\tif x <= 0 {"},
                {"id": "missing-file", "file": "nope.go", "find": "a", "replace": "b"},
            ]), encoding="utf-8")

            res = run_semantic_patches(root, pfile, "", check_only=True)
            self.assertEqual(res["verdict"], "invalid", res)
            self.assertEqual(len(res["errors"]), 3, res)
            by_id = {e["id"]: e for e in res["errors"]}
            self.assertEqual(by_id["ws-miss"]["reason"], "find_not_found")
            cands = by_id["ws-miss"]["candidates"]
            self.assertTrue(cands, res)
            self.assertEqual(cands[0]["exact"], "\treturn x + 1")
            self.assertEqual(cands[0]["difference"], "leading_whitespace")
            self.assertEqual(cands[0]["line"], 9)
            self.assertEqual(by_id["dup-hit"]["reason"], "ambiguous_find")
            self.assertEqual(by_id["dup-hit"]["matched_lines"], [3, 6])
            self.assertEqual(by_id["missing-file"]["reason"], "invalid_target")

            ok_file = root / "ok.json"
            ok_file.write_text(json.dumps([
                {"id": "good", "file": "reader.go", "find": "\treturn x + 1", "replace": "\treturn x"},
            ]), encoding="utf-8")
            proc = _cli("patches", str(ok_file), "--root", str(root), "--check", "--json")
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            ok_res = json.loads(proc.stdout)
            self.assertTrue(ok_res["checked_only"])
            self.assertEqual(ok_res["total_patches"], 1)

    def test_explicit_timeout_not_silently_capped_and_reported(self):
        with tempfile.TemporaryDirectory(prefix="rt_to_") as td:
            root = Path(td)
            (root / "m.py").write_text("VAL = 1\n", encoding="utf-8")
            (root / "t.py").write_text(
                "import time, unittest\nimport m\n"
                "class T(unittest.TestCase):\n"
                "    def test_v(self):\n"
                "        if m.VAL == 2: time.sleep(2.4)\n"
                "        self.assertEqual(m.VAL, 1)\n",
                encoding="utf-8",
            )
            pfile = root / "faults.json"
            pfile.write_text(json.dumps([
                {"id": "slow-kill", "file": "m.py", "find": "VAL = 1", "replace": "VAL = 2"},
            ]), encoding="utf-8")

            res_explicit = run_semantic_patches(
                root,
                pfile,
                f"{sys.executable} -B -m unittest t",
                per_test_timeout_s=6.0,
            )
            self.assertEqual(res_explicit["patch_timeout_seconds"], 6.0, res_explicit)
            self.assertEqual(res_explicit["verdict"], "pass", res_explicit)
            self.assertEqual(res_explicit["killed"], 1, res_explicit)

            res_auto = run_semantic_patches(
                root,
                pfile,
                f"{sys.executable} -B -m unittest t",
            )
            self.assertGreaterEqual(res_auto["patch_timeout_seconds"], 2.0, res_auto)
            self.assertLessEqual(res_auto["patch_timeout_seconds"], 15.0, res_auto)
            self.assertEqual(res_auto["timeout"], 1, res_auto)
            self.assertEqual(res_auto["verdict"], "inconclusive", res_auto)


    def test_workspace_subpackage_root_emits_escape_hint(self):
        with tempfile.TemporaryDirectory(prefix="rt_ws_") as td:
            mono = Path(td) / "mono"
            pkg = mono / "packages" / "core"
            pkg.mkdir(parents=True)
            (mono / "pnpm-workspace.yaml").write_text("packages:\n  - packages/*\n", encoding="utf-8")
            (mono / "node_modules" / ".pnpm" / "fake_vitest").mkdir(parents=True)
            (pkg / "node_modules").mkdir(parents=True)
            os.symlink("../../../node_modules/.pnpm/fake_vitest", pkg / "node_modules" / "vitest")
            (pkg / "mod.js").write_text("export const x = 1;\n", encoding="utf-8")
            pfile = pkg / "faults.json"
            pfile.write_text(json.dumps([
                {"id": "p1", "file": "mod.js", "find": "x = 1", "replace": "x = 2"},
            ]), encoding="utf-8")

            chk = run_semantic_patches(pkg, pfile, "", check_only=True)
            self.assertEqual(chk["verdict"], "pass", chk)
            self.assertTrue(chk.get("warnings"), chk)
            self.assertIn("monorepo root", chk["warnings"][0])

            bad = run_semantic_patches(
                pkg,
                pfile,
                f"{sys.executable} -c \"import sys; sys.stderr.write('Error: Cannot find module fake\\nNode.js v22.0.0\\n'); raise SystemExit(1)\"",
            )
            self.assertEqual(bad["verdict"], "invalid", bad)
            self.assertIn("Cannot find module", bad["reason"])
            self.assertIn("monorepo root", bad["reason"])


if __name__ == "__main__":
    unittest.main()
