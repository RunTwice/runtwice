"""End-to-end checks with a temporary synthetic label printer."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


DRIVER = r'''
import json, sys
from pathlib import Path

assert sys.dont_write_bytecode and len(sys.argv) == 3
assert Path(sys.argv[0]).is_absolute() and Path(sys.argv[0]).parent == Path.cwd()
assert sys.argv[1] == "--subject"
subject = Path(sys.argv[2])
assert subject.is_absolute()
inputs = json.load(sys.stdin)
assert inputs == {"target":{"text":"é"}, "control":{"text":"a"},
                  "missed":{"text":"é", "preview":True}}
with open("calls", "a") as calls:
    print(subject, file=calls)
result = {}
for key, job in inputs.items():
    events = ["load", "align", "ink", "eject"]
    text = job["text"]
    if job.get("preview"):
        events.remove("ink")
    elif text == "é":
        text = (subject / "font" / "glyph").read_text(encoding="utf-8")
    result[key] = {"events":events, "observed":{"print":[text, 1]}}
'''


class VerifierTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        self.root = base / "print lab"
        self.root.mkdir()
        self.before, self.after = base / "oak", base / "ash"
        for folder, glyph in [(self.before, "?"), (self.after, "é")]:
            (folder / "font").mkdir(parents=True)
            (folder / "font/glyph").write_text(glyph, encoding="utf-8")
        self.manifest = self.root / "experiment.json"
        self.driver = self.root / "driver.py"
        self.cases = {
            key: dict(input={"text": value}, required_order=["load", "ink", "eject"],
                      expected={"print": [value, 1]})
            for key, value in [("target", "é"), ("control", "a"), ("missed", "é")]
        }
        self.cases["target"]["failure"] = {"print": ["?", 1]}
        self.cases["missed"]["input"]["preview"] = True
        self.cases["control"]["required_order"] = ["align", "eject"]
        self.save()
        self.script()

    def save(self):
        self.manifest.write_text(json.dumps(dict(schema=2, name="labels", cases=self.cases)))

    def script(self, change="", output="print(json.dumps(result, ensure_ascii=False))"):
        self.driver.write_text(DRIVER + change + "\n" + output, encoding="utf-8")

    def invoke(self, *args):
        return subprocess.run([sys.executable, "-B", "-m", "runtwice", "verify",
                               str(self.root), *args], capture_output=True,
                              encoding="utf-8", timeout=10)

    def check(self, error=None):
        proc = self.invoke("--before", str(self.before), "--after", str(self.after), "--json")
        self.assertEqual(proc.returncode, int(error is not None), proc.stderr + proc.stdout)
        self.assertEqual(proc.stderr, "")
        report = json.loads(proc.stdout)
        self.assertIs(report["ok"], error is None)
        if error is None:
            self.assertEqual(report["errors"], [])
        else:
            self.assertIn(error, " ".join(report["errors"]))
        return report

    def test_batch(self):
        report = self.check()
        self.assertEqual((self.root / "calls").read_text().splitlines(),
                         list(map(str, (self.before, self.after))))
        for key, path in [("manifest", self.manifest), ("driver", self.driver)]:
            self.assertEqual(report["sha256"][key], hashlib.sha256(path.read_bytes()).hexdigest())
        for side in ("before", "after"):
            self.assertGreaterEqual(report["seconds"][side], 0)
            self.assertEqual(len(report["sha256"][side]), 64)
            for case, row in report["cases"].items():
                evidence = row[side]
                self.assertIs(evidence["triggered"], case != "missed")
                verdict = {"target": "fail" if side == "before" else "pass",
                           "control": "pass", "missed": "inconclusive"}[case]
                self.assertEqual(evidence["verdict"], verdict)
        self.assertEqual(report["cases"]["target"]["before"]["observed"], {"print":["?", 1]})

    def test_correct_value_does_not_prove_order(self):
        for events in [["load", "eject", "ink"], ["load", "align", "eject"]]:
            with self.subTest(events=events):
                self.script(f'result["target"]["events"] = {events!r}')
                evidence = self.check("target/after")["cases"]["target"]["after"]
                self.assertEqual(evidence["events"], events)
                self.assertFalse(evidence["triggered"])
                self.assertEqual(evidence["verdict"], "inconclusive")
                self.assertEqual(evidence["observed"], self.cases["target"]["expected"])

    def test_wrong_failure_and_typed_comparison(self):
        for value in [["!", 1], ["?", True], ["?", 1.0], ["é", 1]]:
            with self.subTest(value=value):
                self.script(f'result["target"]["observed"]["print"] = {value!r}')
                self.check("target/before")
        self.script('result["target"]["observed"]["print"] = ["?", 1]')
        self.check("target/after")

    def test_controls(self):
        for change, error in [
            ('result["control"]["events"].remove("align")', "control/before"),
            ('result["control"]["observed"] = {"print":["a", False]}', "control/after"),
            ('result["missed"]["events"].insert(2, "ink")', "unexpectedly triggered"),
            ('result["missed"]["observed"] = {"print":[]}', "missed/after"),
        ]:
            with self.subTest(change=change):
                self.script(change)
                self.check(error)

    def test_invalid_evidence(self):
        for change, error in [
            ('del result["missed"]', "driver output"),
            ('result["control"]["verdict"] = "pass"', "control requires"),
            ('result["target"]["triggered"] = False', "target requires"),
            ('result["target"]["input"] = {"text":"x"}', "target requires"),
            ('result["missed"]["events"] = []', "missed.events"),
            ('result["target"]["events"] += ["ink"]', "distinct"),
            ('result["target"]["events"] += [" "]', "target.events"),
            ('result["control"]["observed"] = {}', "control.observed"),
            ('result["control"]["observed"] = None', "control.observed"),
        ]:
            with self.subTest(change=change):
                self.script(change)
                self.check(error)

    def test_invalid_streams(self):
        for output, error in [
            ("""print('{"a":{"x":1,"x":1}}')""", "duplicate"),
            ('print("[1e500]")', "non-finite"),
            ('print("NaN")', "non-finite"),
            ('print("{} {}")', "Extra data"),
            ('sys.stdout.buffer.write(bytes([255]))', "utf-8"),
            ('sys.exit("paper jam")', "paper jam"),
        ]:
            with self.subTest(output=output):
                self.script(output=output)
                self.check(error)

    def test_declaration(self):
        self.manifest.write_text('{"schema":2,"schema":2}')
        self.check("duplicate")
        self.cases["target"]["failure"] = self.cases["target"]["expected"]
        self.save()
        self.check("must differ")
        self.cases["target"]["failure"] = {"print": ["?", 1]}
        self.cases["missed"]["required_order"].reverse()
        self.save()
        self.check("share required_order")
        self.cases["missed"]["required_order"].reverse()
        self.cases["control"]["input"] = {}
        self.save()
        self.check("control.input")
        self.assertFalse((self.root / "calls").exists())

    def test_keep_other_side_on_error(self):
        self.script('if result["target"]["observed"]["print"][0] == "?": sys.exit("jam")')
        report = self.check("before driver exited 1 jam")
        self.assertEqual(report["cases"]["target"]["after"]["verdict"], "pass")

    def test_text_report(self):
        proc = self.invoke("--before", str(self.before), "--after", str(self.after))
        self.assertEqual(proc.returncode, 0, proc.stdout)
        for word in ("labels OK", "before", "after", "inconclusive", "triggered", "observed"):
            self.assertIn(word, proc.stdout)

    def test_stale_tree(self):
        for name in (".git", "build", "__pycache__"):
            (self.after / name).mkdir()
            (self.after / name / "noise").write_text("different")
        (self.after / "font/glyph").write_text("?")
        self.check("identical")
        self.assertFalse((self.root / "calls").exists())

    def test_changed_inputs(self):
        self.script('Path("experiment.json").write_text("{}")')
        self.check("changed during before: manifest")
        self.save()
        self.script('Path(__file__).write_text("")')
        self.check("changed during before: driver")
        self.script('(subject / "font/glyph").write_text("!")')
        self.check("changed during before: before")

    def test_helper_identity(self):
        helper = self.root / "driver.cpp"
        helper.write_text("first")
        initial = self.check()["sha256"]
        helper.write_text("second")
        updated = self.check()["sha256"]
        self.assertNotEqual(initial["helpers"], updated["helpers"])
        self.assertEqual(initial["engine"], updated["engine"])
        self.script('Path("driver.cpp").write_text("unexpected")')
        self.check("changed during before: helpers")

    def test_paths_and_usage(self):
        proc = self.invoke("--before", str(self.before))
        self.assertEqual((proc.returncode, proc.stdout), (2, ""))
        (self.before / "link").symlink_to(self.after)
        self.check("link")
        self.before = self.driver
        self.check("directory")
        self.assertFalse((self.root / "calls").exists())
