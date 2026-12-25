import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from runtwice import __main__ as cli
from runtwice.mutate import run_semantic_patches, run_targeted_mutation


def invoke(*args, data: bytes = b""):
    with patch.object(sys, "argv", ["runtwice", *args]), \
         patch.object(sys, "stdin", io.TextIOWrapper(io.BytesIO(data))), \
         patch.object(sys, "stdout", new_callable=io.StringIO) as out:
        code = cli.main()
        return code, out.getvalue()


class BlueprintAndPatchSandboxTests(unittest.TestCase):
    def test_blueprint_tiers_rejected_tools_and_failure_bundles(self):
        py = sys.executable
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bp_file = root / "bp.json"
            fail_dir = root / "failures"
            bp = {
                "schema": 1,
                "project": "Demo",
                "intent": "Tiered fast/gate checks with failure capture",
                "leverage_points": ["isolated logic"],
                "oss_recommendations": [
                    {"tool": "Hypothesis", "purpose": "property shrinking", "search_or_install": "pip install hypothesis"}
                ],
                "rejected_tools": [
                    {"tool": "HeavyTool", "reason": "requires external daemon not available in local dev"}
                ],
                "checks": [
                    {
                        "id": "fast-pass",
                        "topic": "property",
                        "kind": "project_native",
                        "tier": "fast",
                        "why": "quick check",
                        "command": f"{py} -c 'print(\"ok\")'",
                        "budget_seconds": 5,
                    },
                    {
                        "id": "gate-fail",
                        "topic": "mutation",
                        "kind": "runtwice",
                        "tier": "gate",
                        "why": "catch gap",
                        "command": f"{py} -c 'print(\"mutant survived\"); raise SystemExit(1)'",
                        "budget_seconds": 5,
                    },
                ],
            }
            bp_file.write_text(json.dumps(bp), encoding="utf-8")

            code, out = invoke("blueprint", "validate", str(bp_file), "--json")
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)["verdict"], "pass")

            # Filter --tier fast -> passes
            code, out = invoke("blueprint", "run", str(bp_file), "--tier", "fast", "--json")
            self.assertEqual(code, 0)
            res = json.loads(out)
            self.assertEqual(res["verdict"], "pass")
            self.assertEqual([r["id"] for r in res["results"]], ["fast-pass"])

            # Filter --tier soak (none defined) -> inconclusive (exit 2)
            code, out = invoke("blueprint", "run", str(bp_file), "--tier", "soak", "--json")
            self.assertEqual(code, 2)
            self.assertEqual(json.loads(out)["verdict"], "inconclusive")

            # Run all with --save-failures -> creates failure bundle for gate-fail
            code, out = invoke(
                "blueprint", "run", str(bp_file),
                "--save-failures", str(fail_dir), "--json",
            )
            self.assertEqual(code, 1)
            res = json.loads(out)
            self.assertEqual(res["verdict"], "fail")
            self.assertEqual(len(res["failure_bundles"]), 1)
            bundle = json.loads(Path(res["failure_bundles"][0]).read_text(encoding="utf-8"))
            self.assertEqual(bundle["check_id"], "gate-fail")
            self.assertEqual(bundle["status"], "fail")
            self.assertIn("mutant survived", bundle["excerpt"])

    def test_blueprint_invalid_schemas(self):
        with tempfile.TemporaryDirectory() as tmp:
            bp_file = Path(tmp) / "bad.json"
            for payload in (
                {"schema": 2},
                {"schema": 1, "project": "x", "intent": "y", "leverage_points": [], "checks": []},
                {
                    "schema": 1, "project": "x", "intent": "y", "leverage_points": ["a"],
                    "rejected_tools": [{"tool": "x"}],
                    "checks": [{"id": "c1", "topic": "fuzz", "kind": "runtwice", "why": "w", "command": "true", "budget_seconds": 5}],
                },
                {
                    "schema": 1, "project": "x", "intent": "y", "leverage_points": ["a"],
                    "checks": [{"id": "c1", "topic": "fuzz", "kind": "runtwice", "tier": "bogus", "why": "w", "command": "true", "budget_seconds": 5}],
                },
            ):
                bp_file.write_text(json.dumps(payload), encoding="utf-8")
                code, out = invoke("blueprint", "validate", str(bp_file), "--json")
                self.assertEqual(code, 2)
                self.assertEqual(json.loads(out)["verdict"], "invalid")

    def test_cross_language_semantic_patches_and_inode_safety(self):
        py = sys.executable
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Non-Python target file (e.g., config/policy/Go-like source tested by shell command)
            target = root / "policy.txt"
            orig_text = "ALLOW_ADMIN=true\nMAX_RETRIES=3\nAUDIT_LOG=enabled\n"
            target.write_text(orig_text, encoding="utf-8")

            # Test checks ALLOW_ADMIN and MAX_RETRIES, but forgets to check AUDIT_LOG!
            test_cmd = (
                f"{py} -c 's=open(\"policy.txt\").read(); "
                "assert \"ALLOW_ADMIN=true\" in s and \"MAX_RETRIES=3\" in s'"
            )
            patches = {
                "patches": [
                    {
                        "id": "break-retries",
                        "file": "policy.txt",
                        "description": "bump max retries",
                        "find": "MAX_RETRIES=3",
                        "replace": "MAX_RETRIES=99",
                    },
                    {
                        "id": "disable-audit",
                        "file": "policy.txt",
                        "description": "disable audit logging",
                        "find": "AUDIT_LOG=enabled",
                        "replace": "AUDIT_LOG=disabled",
                    },
                ]
            }
            st_before = os.stat(target)
            code, out = invoke(
                "run", "patches", "-", "--root", str(root),
                "--test-cmd", test_cmd, "--json",
                data=json.dumps(patches).encode(),
            )
            st_after = os.stat(target)
            self.assertEqual(st_before.st_ino, st_after.st_ino)
            self.assertEqual(st_before.st_mtime_ns, st_after.st_mtime_ns)
            self.assertEqual(target.read_text(encoding="utf-8"), orig_text)

            data = json.loads(out)
            self.assertEqual(code, 1, data)
            self.assertEqual(data["verdict"], "fail")
            self.assertEqual(data["killed"], 1)
            self.assertEqual(data["survived"], 1)
            outcomes = {r["id"]: r["outcome"] for r in data["results"]}
            self.assertEqual(outcomes, {"break-retries": "killed", "disable-audit": "survived"})

            # Non-unique or missing find -> invalid
            bad = run_semantic_patches(
                root,
                str(root / "missing.json"),
                test_cmd,
            )
            self.assertEqual(bad["verdict"], "invalid")
            bad_file = root / "bad_patches.json"
            bad_file.write_text(json.dumps([{"id": "dup", "file": "policy.txt", "find": "=", "replace": ":"}]), encoding="utf-8")
            bad2 = run_semantic_patches(root, bad_file, test_cmd)
            self.assertEqual(bad2["verdict"], "invalid")
            self.assertIn("matched 3 time", bad2["reason"])

    def test_mutate_hardlink_never_modifies_original_inode_or_content(self):
        py = sys.executable
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "logic.py"
            orig_text = "def check(x):\n    return x >= 5\n"
            target.write_text(orig_text, encoding="utf-8")
            (root / "test_logic.py").write_text(
                "import unittest\nfrom logic import check\n"
                "class T(unittest.TestCase):\n"
                "    def test_ok(self):\n"
                "        self.assertTrue(check(5))\n"
                "        self.assertFalse(check(4))\n"
                "if __name__ == '__main__': unittest.main()\n",
                encoding="utf-8",
            )
            st_before = os.stat(target)
            rep = run_targeted_mutation(root, "logic.py", f"{py} -B -m unittest test_logic.py")
            st_after = os.stat(target)
            self.assertEqual(rep["verdict"], "pass")
            self.assertEqual(st_before.st_ino, st_after.st_ino)
            self.assertEqual(st_before.st_mtime_ns, st_after.st_mtime_ns)
            self.assertEqual(target.read_text(encoding="utf-8"), orig_text)

    def test_patches_compile_error_is_never_counted_as_killed(self):
        py = sys.executable
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "app.py"
            target.write_text("VALUE = 1\n", encoding="utf-8")
            # Simulate a Go-like compile error output in test_cmd
            go_err_cmd = f"{py} -c 'import sys; sys.stderr.write(\"# pkg [pkg.test]\\npkg/foo.go:10:3: declared and not used: gen\\nFAIL pkg [build failed]\\n\"); sys.exit(1)'"
            # Override baseline check by passing only when VALUE == 1
            test_cmd = f"{py} -c 'import sys; s=open(\"app.py\").read(); sys.exit(0) if \"VALUE = 1\" in s else (sys.stderr.write(\"# pkg\\nfoo.go:10:3: declared and not used: gen\\n\"), sys.exit(1))[1]'"
            patches = [{"id": "bad-edit", "file": "app.py", "find": "VALUE = 1", "replace": "VALUE = 2"}]
            code, out = invoke(
                "run", "patches", "-", "--root", str(root),
                "--test-cmd", test_cmd, "--json",
                data=json.dumps(patches).encode(),
            )
            data = json.loads(out)
            self.assertEqual(code, 2, data)
            self.assertEqual(data["verdict"], "inconclusive")
            self.assertEqual(data["killed"], 0)
            self.assertEqual(data["compile_errors"], 1)
            self.assertEqual(data["results"][0]["outcome"], "compile_error")
            self.assertIn("declared and not used: gen", data["results"][0]["detail"])

            # Also verify real Python SyntaxError + explicit --build-cmd
            build_cmd = f"{py} -m py_compile app.py"
            run_cmd = f"{py} -c 'import app; assert app.VALUE == 1'"
            syn_patches = [{"id": "syn-break", "file": "app.py", "find": "VALUE = 1", "replace": "VALUE = ("}]
            code2, out2 = invoke(
                "run", "patches", "-", "--root", str(root),
                "--build-cmd", build_cmd, "--test-cmd", run_cmd, "--json",
                data=json.dumps(syn_patches).encode(),
            )
            d2 = json.loads(out2)
            self.assertEqual(code2, 2, d2)
            self.assertEqual(d2["verdict"], "inconclusive")
            self.assertEqual(d2["killed"], 0)
            self.assertEqual(d2["compile_errors"], 1)
            self.assertEqual(d2["results"][0]["outcome"], "compile_error")
            del go_err_cmd

    def test_patches_extracts_failing_test_name_and_help_schema(self):
        py = sys.executable
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "app.txt"
            target.write_text("ok\n", encoding="utf-8")
            test_cmd = f"{py} -c 'import sys; s=open(\"app.txt\").read(); sys.exit(0) if \"ok\" in s else (print(\"--- FAIL: TestImportantGuard (0.01s)\\nFAIL\"), sys.exit(1))[1]'"
            patches = [{"id": "flip", "file": "app.txt", "find": "ok", "replace": "bad"}]
            code, out = invoke(
                "run", "patches", "-", "--root", str(root),
                "--test-cmd", test_cmd, "--json",
                data=json.dumps(patches).encode(),
            )
            data = json.loads(out)
            self.assertEqual(code, 0, data)
            self.assertEqual(data["results"][0]["outcome"], "killed")
            self.assertIn("TestImportantGuard", data["results"][0]["detail"])

        with patch.object(sys, "argv", ["runtwice", "run", "patches", "--help"]),              patch.object(sys, "stdout", new_callable=io.StringIO) as h_out:
            with self.assertRaises(SystemExit) as ctx:
                cli.main()
            self.assertEqual(ctx.exception.code, 0)
            help_text = h_out.getvalue()
            self.assertIn('"find"', help_text)
            self.assertIn('"replace"', help_text)
            self.assertIn("--build-cmd", help_text)

    def test_version_flag_and_subcommand_and_goflags_and_detail_context(self):
        from runtwice import __version__
        from runtwice.mutate import _classify_failure, _run_cmd

        code, out = invoke("version")
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), f"runtwice {__version__}")

        code, jout = invoke("version", "--json")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(jout)["version"], __version__)

        with patch.object(sys, "argv", ["runtwice", "--version"]),              patch.object(sys, "stdout", new_callable=io.StringIO) as v_out:
            with self.assertRaises(SystemExit) as ctx:
                cli.main()
            self.assertEqual(ctx.exception.code, 0)
            self.assertIn(__version__, v_out.getvalue())

        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {"GOFLAGS": "-mod=readonly"}, clear=False):
                status, _sec, detail = _run_cmd(
                    f"{sys.executable} -c 'import os,sys; print(os.environ.get(\"GOFLAGS\",\"\")); sys.exit(1)'",
                    Path(tmp),
                    5.0,
                )
                self.assertEqual(status, "fail")
                self.assertIn("-mod=readonly", detail)
                self.assertIn("-buildvcs=false", detail)

        st1, d1 = _classify_failure(
            "",
            "error obtaining VCS status: exit status 128\n\tUse -buildvcs=false to disable VCS stamping.\n",
            1,
        )
        self.assertEqual(st1, "compile_error")
        self.assertIn("error obtaining VCS status", d1)
        self.assertIn("-buildvcs=false", d1)

        st2, d2 = _classify_failure(
            "--- FAIL: TestAuthGuard (0.01s)\n    auth_test.go:42: expected 401, got 200\nFAIL\n",
            "",
            1,
        )
        self.assertEqual(st2, "fail")
        self.assertIn("TestAuthGuard", d2)
        self.assertIn("expected 401, got 200", d2)
