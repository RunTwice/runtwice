"""Cross-runner evidence for classifying nonzero mutation test exits."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

from runtwice.patches import _classify_failure, run_semantic_patches


class FailureSignalTests(unittest.TestCase):
    def test_unittest_setup_assertion_runs_zero_tests(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "test_price.py").write_text(
                "import unittest\n"
                "class Price(unittest.TestCase):\n"
                "    @classmethod\n"
                "    def setUpClass(cls):\n"
                "        assert 100 >= 100, 'failed to prepare data'\n"
                "    def test_price(self):\n"
                "        self.assertEqual(90, 90)\n",
                encoding="utf-8",
            )
            source = root / "faults.json"
            source.write_text(json.dumps([
                {"id": "setup", "file": "test_price.py", "find": ">= 100", "replace": "> 100"}
            ]), encoding="utf-8")
            result = run_semantic_patches(root, source, f'"{sys.executable}" -B -m unittest test_price')
            self.assertEqual(result["verdict"], "inconclusive", result)
            self.assertEqual(result["killed"], 0)
            self.assertEqual(result["unattributed"], 1)

    def test_zero_tests_override_a_bare_assertion(self):
        output = "AssertionError: fixture failed\nRan 0 tests in 0.001s\nFAILED (errors=1)"
        self.assertEqual(_classify_failure("", output, 1)[0], "unattributed")
        self.assertEqual(_classify_failure("", "AssertionError: price was 100", 1)[0], "fail")

    def test_node_tap_records_require_a_test_assertion(self):
        # Node 22 writes TAP by default when stdout is a pipe.
        header = "TAP version 13\n# Subtest: discount\nnot ok 1 - discount\n  ---\n"
        assertion = "  failureType: 'testCodeFailure'\n  code: 'ERR_ASSERTION'\n  name: 'AssertionError'\n  ...\n"
        status, detail = _classify_failure(header + assertion, "", 1)
        self.assertEqual(status, "fail")
        self.assertIn("discount", detail)
        for body in (
            "  failureType: 'hookFailed'\n  code: 'ERR_ASSERTION'\n  ...",
            "  failureType: 'testCodeFailure'\n  code: 'ERR_TEST_FAILURE'\n  ...",
            "  failureType: 'testCodeFailure'\n  ...\nnot ok 2 - another\n  code: 'ERR_ASSERTION'",
            "  failureType: 'testCodeFailure'\n  ...\n  code: 'ERR_ASSERTION'",
        ):
            with self.subTest(body=body):
                self.assertEqual(_classify_failure(header + body, "", 1)[0], "unattributed")

    def test_node_spec_cross_alone_is_not_evidence(self):
        for output in (
            "Error [ERR_MODULE_NOT_FOUND]: Cannot find module\n✖ test.mts (62ms)",
            "✖ Failed to install dependencies",
            "✖ discount\n  Error: setup failed",
        ):
            with self.subTest(output=output):
                self.assertEqual(_classify_failure(output, "", 1)[0], "unattributed")
        msg = "✖ discount (1.1ms)\n  AssertionError [ERR_ASSERTION]: expected 90"
        self.assertEqual(_classify_failure(msg, "", 1)[0], "fail")

    def test_node_todo_failure_cannot_explain_an_unrelated_exit(self):
        tap = (
            "not ok 1 - future check # TODO\n  ---\n"
            "  failureType: 'testCodeFailure'\n  code: 'ERR_ASSERTION'\n  ...\n"
            "not ok 2 - module load\n  ---\n  code: 'ERR_TEST_FAILURE'\n  ...\n"
        )
        spec = (
            "✖ future check (0.2ms) # TODO\n  AssertionError [ERR_ASSERTION]: expected 90\n"
            "✖ module load (1.1ms)\n  Error: module missing\n"
        )
        for output in (tap, spec):
            with self.subTest(output=output):
                self.assertEqual(_classify_failure(output, "", 1)[0], "unattributed")

    def test_google_test_typed_and_parameterized_cases(self):
        for case in ("Discount.Price", "Discount/0.Price", "All/Discount.Price/0"):
            with self.subTest(case=case):
                line = f"[  FAILED  ] {case} (0 ms)"
                status, detail = _classify_failure(line, "", 1)
                self.assertEqual(status, "fail")
                self.assertIn(case, detail)
        self.assertEqual(_classify_failure("[  FAILED  ] 1 test", "", 1)[0], "unattributed")

    def test_sanitizer_summary_and_unity_failures_are_attributed(self):
        asan_err = (
            "==3190964==ERROR: AddressSanitizer: heap-use-after-free on address 0x6060\n"
            "SUMMARY: AddressSanitizer: heap-use-after-free cJSON_Utils.c:1342 in merge_patch\n"
            "==3190964==ABORTING\n"
        )
        st_asan, d_asan = _classify_failure("", asan_err, 1)
        self.assertEqual(st_asan, "fail")
        self.assertIn("SUMMARY: AddressSanitizer:", d_asan)

        unity_out = (
            "tests/misc_utils_tests.c:94:apply_patches_test_op_should_compare_raw_values:"
            "FAIL: Expected 0 Was 3\n"
        )
        st_u, d_u = _classify_failure(unity_out, "", 1)
        self.assertEqual(st_u, "fail")
        self.assertIn("tests/misc_utils_tests.c:94:", d_u)

    def test_unattributed_extracts_root_error_instead_of_node_version_tail(self):
        node_err = (
            "node:internal/modules/cjs/loader:1210\n"
            "  throw err;\n"
            "Error: Cannot find module '/node_modules/.pnpm/vitest/vitest.mjs'\n"
            "  code: 'MODULE_NOT_FOUND'\n"
            "    at Function._resolveFilename (node:internal/modules/cjs/loader:1207:15)\n"
            "Node.js v22.22.3\n"
        )
        status, detail = _classify_failure("", node_err, 1)
        self.assertEqual(status, "unattributed")
        self.assertIn("Cannot find module", detail)
        self.assertNotIn("Node.js v22.22.3", detail)
