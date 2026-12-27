"""An offline example that runs from the installed package in a temporary directory."""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

from .patches import run_semantic_patches


def run_demo() -> dict:
    """Check that the same discount mutation survives one suite and fails the other."""
    with tempfile.TemporaryDirectory(prefix="runtwice-demo-") as td:
        base = Path(td)
        root = base / "shop"
        root.mkdir()
        (root / "pricing.py").write_text(
            "def price(total):\n    return total - total // 10 if total >= 100 else total\n",
            encoding="utf-8",
        )
        source = base / "faults.json"
        mutation = {
            "id": "discount",
            "file": "pricing.py",
            "find": ">= 100",
            "replace": "> 100",
        }
        source.write_text(json.dumps([mutation]), encoding="utf-8")
        command = [
            sys.executable,
            "-I",
            "-B",
            "-m",
            "unittest",
            "discover",
            "-s",
            ".",
            "-p",
            "test_price.py",
        ]
        test_cmd = (
            subprocess.list2cmdline(command) if os.name == "nt" else shlex.join(command)
        )
        trials = {}
        for label, inputs in (
            ("weak", [(50, 50), (200, 180)]),
            ("strong", [(99, 99), (100, 90), (200, 180)]),
        ):
            (root / "test_price.py").write_text(
                "import unittest\nfrom pricing import price\n\n"
                "class Discount(unittest.TestCase):\n    def test_price(self):\n"
                + "".join(
                    f"        self.assertEqual(price({total}), {expected})\n"
                    for total, expected in inputs
                ),
                encoding="utf-8",
            )
            trials[label] = run_semantic_patches(root, source, test_cmd)

    ok = (
        trials["weak"]["verdict"] == "fail"
        and trials["weak"].get("survived") == 1
        and trials["strong"]["verdict"] == "pass"
        and trials["strong"].get("killed") == 1
    )
    return {
        "demo": True,
        "verdict": "pass" if ok else "inconclusive",
        "reason": "The boundary test caught the discount error."
        if ok
        else "Unexpected demo result. Inspect both trials.",
        **trials,
    }
