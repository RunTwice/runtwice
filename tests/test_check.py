import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from runtwice import __main__ as cli


SAMPLE = {"basis": "An empty queue has size zero",
          "rule": {"kind": "exact", "expected": 0}, "observed": 0}


def invoke(*args, data=b""):
    with patch.object(sys, "argv", ["runtwice", *args]), \
         patch.object(sys, "stdin", io.TextIOWrapper(io.BytesIO(data))), \
         patch.object(sys, "stdout", new_callable=io.StringIO) as output:
        code = cli.main()
        return code, output.getvalue()


class CommandTests(unittest.TestCase):
    def test_help(self):
        with patch.object(sys, "argv", ["runtwice", "check", "--help"]), \
             patch.object(sys, "stdout", new_callable=io.StringIO) as output, \
             self.assertRaises(SystemExit) as exit_info:
            cli.main()
        self.assertEqual(exit_info.exception.code, 0)
        self.assertIn("python3 -m runtwice check - --json", output.getvalue())

    def test_verify_dispatch(self):
        with patch.object(cli, "verify", return_value={"ok": True}) as verify:
            self.assertEqual(invoke("verify", "demo", "--pair", "pair", "--json"),
                             (0, '{"ok": true}\n'))
            verify.assert_called_once_with("demo", None, None, pair="pair")


class CheckTests(unittest.TestCase):
    def expect(self, record, verdict):
        data = record if isinstance(record, bytes) else json.dumps(record).encode()
        code, output = invoke("check", "-", "--json", data=data)
        self.assertEqual(code, {"pass": 0, "fail": 1, "invalid": 2, "inconclusive": 2}[verdict])
        report = json.loads(output)
        self.assertEqual(report["verdict"], verdict)
        self.assertIsInstance(report["reason"], str)
        self.assertTrue(report["reason"].strip())

    def test_file_and_text(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "record.json"
            path.write_text(json.dumps(SAMPLE), encoding="utf-8")
            code, output = invoke("check", str(path))
            self.assertEqual(code, 0)
            self.assertTrue(output.startswith("pass: "))
            code, output = invoke("check", str(path) + ".missing", "--json")
            self.assertEqual(code, 2)
            self.assertEqual(json.loads(output)["verdict"], "invalid")

    def test_rules(self):
        self.expect(SAMPLE | {"observed": False}, "fail")
        self.expect(SAMPLE | {"observed": None, "rule": {"kind": "exact", "expected": None}}, "pass")
        bag = SAMPLE | {"rule": {"kind": "bag", "expected": [1, 2, 1]}}
        self.expect(bag | {"observed": [2, 1, 1]}, "pass")
        self.expect(bag, "fail")
        near = SAMPLE | {"rule": {"kind": "near", "expected": 1, "abs_tol": 1}}
        self.expect(near, "pass")
        self.expect(near | {"observed": True}, "fail")

    def test_subsequence(self):
        record = SAMPLE | {"required_order": ["read", "read", "done"]}
        self.expect(record, "inconclusive")
        self.expect(record | {"events": ["read", "done"]}, "inconclusive")
        self.expect(record | {"events": ["done", "read", "read"], "observed": 1}, "inconclusive")
        self.expect(record | {"events": ["read", "wait", "read", "done"]}, "pass")

    def test_invalid(self):
        self.expect([], "invalid")
        for key in SAMPLE:
            self.expect({k: v for k, v in SAMPLE.items() if k != key}, "invalid")
        for fields in ({"extra": 1}, {"basis": " "}, {"events": "read"}, {"events": [1]},
                       {"required_order": []}, {"required_order": [""]},
                       {"required_order": ["read"], "rule": {"kind": "bag", "expected": 1}},
                       {"required_order": ["read"], "rule": {"kind": "other"}}):
            with self.subTest(fields=fields):
                self.expect(SAMPLE | fields, "invalid")

    def test_strict_json(self):
        prefix = b'{"basis":"zero","rule":{"kind":"exact","expected":0},"observed":'
        for value in (b'0,"observed":1', b'{"x":1,"x":2}', b'NaN', b'Infinity',
                      b'1e999', b'"\xff"', b'0} {'):
            with self.subTest(value=value):
                self.expect(prefix + value + b"}", "invalid")
