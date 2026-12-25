"""Validate the frozen retry inputs with arithmetic independent of the Go driver."""
import json
import os
from pathlib import Path
import subprocess
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from examples.backoff import driver
from runtwice.gotest import test_binary as compile_probe

CASES = json.loads((driver.HERE / "experiment.json").read_bytes())["cases"]


class RetryTests(unittest.TestCase):
    def test_frozen_budget(self):
        budget = 15 * 60 * 1000
        for name, case in CASES.items():
            x = case["input"]
            prior = x["work_ms"] + x["delay_ms"]
            total = prior + x["notify_ms"]
            self.assertEqual(prior <= budget, name != "missed")
            self.assertEqual(total <= budget, name == "control")
            self.assertEqual(case["expected"]["attempts"], 2 if total <= budget else 1)
            self.assertEqual(case["expected"]["outcome"], "success" if total <= budget else "budget")
            if name == "target":
                self.assertEqual(total, 901000)
                self.assertEqual(case["failure"], {"attempts": 2, "outcome": "success"})

    def test_never_inherit_real_time(self):
        fake = SimpleNamespace(returncode=0, stdout='RESULT {"target": {}}\n')
        with patch.dict(os.environ, {"RT_WALL": "explicit"}), patch.object(
                subprocess, "run", return_value=fake) as invoke:
            driver.run(Path("fake"), {"target": CASES["target"]["input"]})
            self.assertEqual(invoke.call_args.kwargs["env"]["RT_WALL"], "")
            self.assertLessEqual(invoke.call_args.kwargs["timeout"], 5)
            with self.assertRaises(ValueError):
                driver.run(Path("fake"), {"control": CASES["control"]["input"]}, wall=True)

    def test_no_production_files(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError), compile_probe(directory, Path("test.go")):
                self.fail("must not build")

    def test_compile_only_production_inputs_and_clean(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for path in ("go.mod", "component.go", "upstream_test.go"):
                (root / path).write_text(path)
            with patch.object(subprocess, "run") as build:
                with compile_probe(root, driver.HERE / "driver.go") as exe:
                    staged = exe.parent
                    self.assertEqual(sorted(x.name for x in staged.iterdir()),
                                     ["component.go", "driver_test.go", "go.mod"])
                    self.assertEqual(build.call_args.kwargs["env"]["GOPROXY"], "off")
                self.assertFalse(staged.exists())
