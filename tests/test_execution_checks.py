"""Tests for CoW/copy write isolation, structured execution checks, and per-run caches."""

import concurrent.futures
import json
import sys
import tempfile
import unittest
from pathlib import Path

from runtwice._execution import detect_zero_tests, parse_go_json, parse_summary_file, parse_vitest_json
from runtwice.patches import run_semantic_patches


class WriteIsolationTests(unittest.TestCase):
    def test_in_place_edits_do_not_mutate_original_workspace(self):
        with tempfile.TemporaryDirectory(prefix="rt_iso_") as td:
            root = Path(td)
            src = root / "calc.py"
            src.write_text("VAL = 1\n", encoding="utf-8")
            golden = root / "golden.txt"
            golden.write_text("original-golden\n", encoding="utf-8")
            local_tmp = root / "scratch.log"
            local_tmp.write_text("untouched-log\n", encoding="utf-8")

            orig_golden = golden.read_text(encoding="utf-8")
            orig_golden_ino = golden.stat().st_ino
            orig_tmp = local_tmp.read_text(encoding="utf-8")
            orig_src = src.read_text(encoding="utf-8")

            (root / "test_iso.py").write_text(
                "from pathlib import Path\n"
                "import unittest\n"
                "import calc\n"
                "class T(unittest.TestCase):\n"
                "    def test_mutates_files(self):\n"
                "        Path('golden.txt').write_text('dirty-golden\\n')\n"
                "        Path('scratch.log').write_text('dirty-log\\n')\n"
                "        self.assertEqual(calc.VAL, 1)\n",
                encoding="utf-8",
            )
            pfile = root / "faults.json"
            pfile.write_text(json.dumps([
                {"id": "change-val", "file": "calc.py", "find": "VAL = 1", "replace": "VAL = 2"},
            ]), encoding="utf-8")

            res = run_semantic_patches(root, pfile, f"{sys.executable} -B -m unittest test_iso")
            self.assertEqual(res["verdict"], "pass", res)
            self.assertIn(res["isolation_mode"], ("reflink", "copy"))
            self.assertEqual(golden.read_text(encoding="utf-8"), orig_golden)
            self.assertEqual(golden.stat().st_ino, orig_golden_ino)
            self.assertEqual(local_tmp.read_text(encoding="utf-8"), orig_tmp)
            self.assertEqual(src.read_text(encoding="utf-8"), orig_src)

    def test_timeout_stops_child_before_lingering_write_touches_root(self):
        with tempfile.TemporaryDirectory(prefix="rt_to_iso_") as td:
            root = Path(td)
            (root / "app.py").write_text("X = 1\n", encoding="utf-8")
            sentinel = root / "sentinel.txt"
            sentinel.write_text("clean", encoding="utf-8")
            (root / "run_slow.py").write_text(
                "import time, app\n"
                "from pathlib import Path\n"
                "if app.X != 1:\n"
                "    time.sleep(2.0)\n"
                "    Path('sentinel.txt').write_text('corrupted')\n",
                encoding="utf-8",
            )
            pfile = root / "faults.json"
            pfile.write_text(json.dumps([
                {"id": "hang", "file": "app.py", "find": "X = 1", "replace": "X = 2"},
            ]), encoding="utf-8")
            res = run_semantic_patches(root, pfile, f"{sys.executable} -B run_slow.py", per_test_timeout_s=0.35)
            self.assertEqual(res["verdict"], "inconclusive", res)
            self.assertEqual(res["timeout"], 1)
            self.assertEqual(sentinel.read_text(encoding="utf-8"), "clean")

    def test_concurrent_runs_on_same_root_are_isolated(self):
        with tempfile.TemporaryDirectory(prefix="rt_conc_") as td:
            root = Path(td)
            (root / "m.py").write_text("def f(): return 10\n", encoding="utf-8")
            (root / "test_m.py").write_text(
                "from pathlib import Path\n"
                "import os, unittest, m\n"
                "class T(unittest.TestCase):\n"
                "    def test_f(self):\n"
                "        Path('marker.txt').write_text(str(os.getpid()))\n"
                "        self.assertEqual(m.f(), 10)\n",
                encoding="utf-8",
            )
            p1 = root / "p1.json"
            p2 = root / "p2.json"
            p1.write_text(json.dumps([{"id": "a", "file": "m.py", "find": "return 10", "replace": "return 11"}]))
            p2.write_text(json.dumps([{"id": "b", "file": "m.py", "find": "return 10", "replace": "return 12"}]))
            cmd = f"{sys.executable} -B -m unittest test_m"
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                f1 = pool.submit(run_semantic_patches, root, p1, cmd)
                f2 = pool.submit(run_semantic_patches, root, p2, cmd)
                r1, r2 = f1.result(), f2.result()
            self.assertEqual(r1["verdict"], "pass", r1)
            self.assertEqual(r2["verdict"], "pass", r2)
            self.assertFalse((root / "marker.txt").exists())


class ExecutionParserTests(unittest.TestCase):
    def test_go_json_ignores_package_pass_and_tracks_skip_and_fail(self):
        empty_pkg = json.dumps({"Action": "pass", "Package": "example.com/pkg"}) + "\n"
        info_empty, _ = parse_go_json(empty_pkg)
        self.assertEqual(info_empty["status"], "observed")
        self.assertEqual(info_empty["executed"], 0)

        mixed = "\n".join([
            json.dumps({"Action": "pass", "Package": "p", "Test": "TestA"}),
            json.dumps({"Action": "skip", "Package": "p", "Test": "TestB"}),
            json.dumps({"Action": "skip", "Package": "p", "Test": "TestC"}),
            json.dumps({"Action": "fail", "Package": "p", "Test": "TestD"}),
            json.dumps({"Action": "output", "Package": "p", "Test": "TestD", "Output": "--- FAIL: TestD (0.00s)\n"}),
        ])
        info_mix, decoded = parse_go_json(mixed)
        self.assertEqual(info_mix["executed"], 2)
        self.assertEqual(info_mix["passed"], 1)
        self.assertEqual(info_mix["failed"], 1)
        self.assertEqual(info_mix["skipped"], 2)
        self.assertIn("p::TestD", info_mix["failed_tests"])
        self.assertIn("--- FAIL: TestD", decoded)

    def test_vitest_json_reads_assertion_results_not_num_pending(self):
        empty = json.dumps({"numTotalTests": 0, "numPendingTests": 0, "testResults": []})
        info_e = parse_vitest_json(empty)
        self.assertEqual(info_e["status"], "observed")
        self.assertEqual(info_e["executed"], 0)

        report = json.dumps({
            "numPendingTests": 99,  # intentionally misleading summary counter
            "testResults": [
                {
                    "name": "math.test.ts",
                    "assertionResults": [
                        {"fullName": "adds numbers", "status": "passed"},
                        {"fullName": "skips slow", "status": "skipped"},
                        {"fullName": "todo case", "status": "todo"},
                        {"fullName": "pending case", "status": "pending"},
                        {"fullName": "subtracts numbers", "status": "failed"},
                    ],
                }
            ],
        })
        info = parse_vitest_json("pnpm preamble\n" + report + "\n")
        self.assertEqual(info["status"], "observed")
        self.assertEqual(info["executed"], 2)
        self.assertEqual(info["passed"], 1)
        self.assertEqual(info["failed"], 1)
        self.assertEqual(info["skipped"], 3)
        self.assertEqual(info["failed_tests"], ["subtracts numbers"])

    def test_summary_file_strict_validation(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "s.json"
            p.write_text(json.dumps({
                "schema_version": 1, "executed": 3, "passed": 3, "failed": 0, "skipped": 1, "tests": ["t1", "t2", "t3"]
            }))
            ok = parse_summary_file(p)
            self.assertEqual(ok["status"], "observed")
            self.assertEqual(ok["executed"], 3)

            p.write_text(json.dumps({
                "schema_version": 1, "executed": True, "passed": 1, "failed": 0, "skipped": 0
            }))
            bad_bool = parse_summary_file(p)
            self.assertEqual(bad_bool["status"], "unparsed")

            p.write_text('{"schema_version": 1, "executed": 1, "executed": 2, "passed": 1, "failed": 0, "skipped": 0}')
            bad_dup = parse_summary_file(p)
            self.assertEqual(bad_dup["status"], "unparsed")

    def test_zero_test_fallback_detection(self):
        self.assertEqual(detect_zero_tests("", "Ran 0 tests in 0.000s\nOK\n")["executed"], 0)
        self.assertEqual(detect_zero_tests("collected 0 items\n", "")["executed"], 0)
        self.assertEqual(detect_zero_tests("No test files found, exiting with code 0\n", "")["executed"], 0)
        self.assertEqual(detect_zero_tests("test result: ok. 0 passed; 0 failed; 0 ignored;\n", "")["executed"], 0)
        self.assertEqual(detect_zero_tests("?   pkg/empty [no test files]\n", "")["executed"], 0)
        self.assertIsNone(detect_zero_tests("ok  pkg/real 0.01s\n?   pkg/empty [no test files]\n", ""))
        self.assertIsNone(detect_zero_tests("test result: ok. 3 passed; 0 failed;\n", ""))


class ExecutionGateAndCacheTests(unittest.TestCase):
    def test_go_json_gates_zero_tests_skip_warning_mutant_skip_and_require_test(self):
        with tempfile.TemporaryDirectory(prefix="rt_gate_") as td:
            root = Path(td)
            (root / "v.py").write_text("V = 1\n", encoding="utf-8")
            (root / "runner.py").write_text(
                "import json, sys, v\n"
                "mode = sys.argv[1]\n"
                "if mode == 'empty':\n"
                "    print(json.dumps({'Action': 'pass', 'Package': 'pkg'}))\n"
                "elif mode == 'skip_on_mut':\n"
                "    act = 'pass' if v.V == 1 else 'skip'\n"
                "    print(json.dumps({'Action': act, 'Package': 'pkg', 'Test': 'TestTarget'}))\n"
                "elif mode == 'high_skip':\n"
                "    print(json.dumps({'Action': 'skip', 'Package': 'pkg', 'Test': 'TestS1'}))\n"
                "    print(json.dumps({'Action': 'skip', 'Package': 'pkg', 'Test': 'TestS2'}))\n"
                "    if v.V == 1:\n"
                "        print(json.dumps({'Action': 'pass', 'Package': 'pkg', 'Test': 'TestTarget'}))\n"
                "    else:\n"
                "        print(json.dumps({'Action': 'fail', 'Package': 'pkg', 'Test': 'TestTarget'}))\n"
                "        print(json.dumps({'Action': 'output', 'Package': 'pkg', 'Test': 'TestTarget', 'Output': '--- FAIL: TestTarget (0.00s)\\n'}))\n"
                "        raise SystemExit(1)\n",
                encoding="utf-8",
            )
            pfile = root / "p.json"
            pfile.write_text(json.dumps([{"id": "flip", "file": "v.py", "find": "V = 1", "replace": "V = 2"}]))

            r_empty = run_semantic_patches(
                root, pfile, f"{sys.executable} -B runner.py empty",
                test_report="go-json", require_execution=True,
            )
            self.assertEqual(r_empty["verdict"], "invalid", r_empty)
            self.assertIn("0 tests", r_empty["reason"])

            r_skip_mut = run_semantic_patches(
                root, pfile, f"{sys.executable} -B runner.py skip_on_mut",
                test_report="go-json", require_execution=True,
            )
            self.assertEqual(r_skip_mut["verdict"], "inconclusive", r_skip_mut)
            self.assertEqual(r_skip_mut["inconclusive"], 1)
            self.assertEqual(r_skip_mut["results"][0]["outcome"], "inconclusive")

            r_hi = run_semantic_patches(
                root, pfile, f"{sys.executable} -B runner.py high_skip",
                test_report="go-json", require_execution=True, require_tests=["TestTarget"],
            )
            self.assertEqual(r_hi["verdict"], "pass", r_hi)
            self.assertTrue(r_hi["complete"])
            self.assertTrue(any(isinstance(w, dict) and w.get("code") == "high_skip_ratio" for w in r_hi.get("warnings", [])))
            self.assertTrue(r_hi["results"][0].get("output_sha256"))

            r_missing_req = run_semantic_patches(
                root, pfile, f"{sys.executable} -B runner.py high_skip",
                test_report="go-json", require_tests=["TestDoesNotExist"],
            )
            self.assertEqual(r_missing_req["verdict"], "invalid", r_missing_req)
            self.assertIn("TestDoesNotExist", r_missing_req["reason"])

    def test_summary_env_stale_cleanup_and_require_execution(self):
        with tempfile.TemporaryDirectory(prefix="rt_sum_") as td:
            root = Path(td)
            (root / "a.py").write_text("A = 1\n", encoding="utf-8")
            (root / "emit.py").write_text(
                "import json, os, a\n"
                "from pathlib import Path\n"
                "if a.A == 1:\n"
                "    Path(os.environ['RUNTWICE_TEST_SUMMARY']).write_text(json.dumps({"
                "'schema_version': 1, 'executed': 1, 'passed': 1, 'failed': 0, 'skipped': 0, 'tests': ['t_a']}))\n",
                encoding="utf-8",
            )
            pfile = root / "p.json"
            pfile.write_text(json.dumps([{"id": "mut", "file": "a.py", "find": "A = 1", "replace": "A = 2"}]))
            res = run_semantic_patches(
                root, pfile, f"{sys.executable} -B emit.py",
                test_report="summary", require_execution=True,
            )
            self.assertEqual(res["verdict"], "inconclusive", res)
            self.assertEqual(res["results"][0]["outcome"], "inconclusive")

    def test_aba_same_length_cache_invalidation_and_cargo_cache_isolation(self):
        with tempfile.TemporaryDirectory(prefix="rt_cache_") as td:
            root = Path(td)
            (root / "mod.txt").write_text("VAL == 1", encoding="utf-8")
            repo_target = root / "target"
            repo_target.mkdir()
            (repo_target / "untouched.txt").write_text("repo-cache", encoding="utf-8")
            # Synthetic compiler keyed strictly by (mtime_ns, size) inside RUNTWICE_CACHE_DIR.
            (root / "check_cached.py").write_text(
                "import json, os, sys\n"
                "from pathlib import Path\n"
                "cache = Path(os.environ['RUNTWICE_CACHE_DIR'])\n"
                "cargo_t = os.environ.get('CARGO_TARGET_DIR', '')\n"
                "assert cargo_t.startswith(str(cache)), f'bad CARGO_TARGET_DIR: {cargo_t}'\n"
                "src = Path('mod.txt')\n"
                "st = src.stat()\n"
                "key = f'{st.st_mtime_ns}:{st.st_size}'\n"
                "cfile = cache / 'state.json'\n"
                "state = json.loads(cfile.read_text()) if cfile.exists() else {}\n"
                "if state.get('key') != key:\n"
                "    state = {'key': key, 'compiled': src.read_text().strip()}\n"
                "    cfile.write_text(json.dumps(state))\n"
                "if state['compiled'] != 'VAL == 1':\n"
                "    print('AssertionError: got ' + state['compiled'])\n"
                "    raise SystemExit(1)\n",
                encoding="utf-8",
            )
            pfile = root / "p.json"
            pfile.write_text(json.dumps([
                {"id": "b-same-len", "file": "mod.txt", "find": "VAL == 1", "replace": "VAL != 1"},
                {"id": "c-same-len", "file": "mod.txt", "find": "VAL == 1", "replace": "VAL == 2"},
            ]))
            res = run_semantic_patches(
                root, pfile, f"{sys.executable} -B check_cached.py", cargo_cache="run"
            )
            self.assertEqual(res["verdict"], "pass", res)
            self.assertEqual(res["killed"], 2)
            self.assertEqual((repo_target / "untouched.txt").read_text(encoding="utf-8"), "repo-cache")
            self.assertEqual(res["evidence"]["cargo_cache"], "run")


if __name__ == "__main__":
    unittest.main()
