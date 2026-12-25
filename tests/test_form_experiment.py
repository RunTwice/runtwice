"""Local schema-2 wiring checks with a synthetic form converter only."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


EXPERIMENT = Path(__file__).resolve().parents[1] / "examples/langbot"
FIXTURE = """\
def form_fields(fields):
    field, = fields
    text = field["options"]
    assert field == {"type": "choice", "key": "color", "options": text}
    print("fixture diagnostic")
    return [{"type": "select", "key": field["key"], "options": [
        {"label": part, "value": part} for part in text.split(",")
    ]}]
"""


class FormExperimentTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        contract = json.loads((EXPERIMENT / "experiment.json").read_text(encoding="utf-8"))
        self.assertEqual(contract["schema"], 2)
        self.cases = contract["cases"]
        self.inputs = {name: case["input"] for name, case in self.cases.items()}

    def run_driver(self, subject):
        return subprocess.run(
            [sys.executable, "-B", str(EXPERIMENT / "driver.py"), "--subject", str(subject)],
            cwd=EXPERIMENT, input=json.dumps(self.inputs), capture_output=True,
            encoding="utf-8", timeout=10,
        )

    def install_fixture(self):
        path = self.root / "src/langbot/pkg/workflow/interaction.py"
        path.parent.mkdir(parents=True)
        path.write_text(FIXTURE, encoding="utf-8")

    def test_contract_and_batch(self):
        self.install_fixture()
        self.assertEqual(self.inputs, {
            "target": {"text": "red，green，blue"},
            "control": {"text": "red,green,blue"},
            "missed": {"text": "red,green,blue"},
        })
        result = self.run_driver(self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        full = ["fullwidth_comma", "form_fields_returned"]
        ascii_order = ["ascii_comma", "form_fields_returned"]
        expected = {"fields": [{"type": "select", "options": [
            {"label": color, "value": color} for color in ("red", "green", "blue")
        ]}]}
        for name, case in self.cases.items():
            self.assertEqual(case["expected"], expected)
            self.assertEqual(case["required_order"], ascii_order if name == "control" else full)
        ordinary = {"events": ascii_order, "observed": expected}
        self.assertEqual(json.loads(result.stdout), {
            "target": {"events": full, "observed": self.cases["target"]["failure"]},
            "control": ordinary,
            "missed": ordinary,
        })

    def test_observations_follow_supplied_text(self):
        self.install_fixture()
        self.inputs["target"] = {"text": "lime,cyan"}
        self.inputs["missed"] = {"text": "lime，cyan"}
        result = self.run_driver(self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        batch = json.loads(result.stdout)
        self.assertEqual(batch["target"]["events"], ["ascii_comma", "form_fields_returned"])
        self.assertEqual(batch["missed"]["events"], ["fullwidth_comma", "form_fields_returned"])
        self.assertEqual(batch["missed"]["observed"]["fields"][0]["options"],
                         [{"label": "lime，cyan", "value": "lime，cyan"}])

    def test_missing_subject_or_module(self):
        for subject in (self.root / "absent", self.root):
            with self.subTest(subject=subject):
                result = self.run_driver(subject)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertIn("interaction.py", result.stderr)
