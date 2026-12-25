"""Offline checks of the observer against a deliberately uncooperative fake."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "cron"

# Advertise both deadlines, ignore removal, and fire only the wrong job.
FIXTURE = """package cron
import "time"

type EntryID int
type FuncJob func()
type Entry struct { Next time.Time }
func (e Entry) Valid() bool { return !e.Next.IsZero() }
func Every(d time.Duration) time.Duration { return d }

type Fake struct {
    entries map[EntryID]Entry
    job FuncJob
}
func New() *Fake { return &Fake{entries: make(map[EntryID]Entry)} }
func (f *Fake) Schedule(d time.Duration, job FuncJob) EntryID {
    id := EntryID(len(f.entries)+1)
    f.entries[id] = Entry{time.Now().Add(d)}
    if d == 2*time.Hour { f.job = job }
    return id
}
func (f *Fake) Start() { time.AfterFunc(71*time.Minute, f.job) }
func (f *Fake) Stop() {}
func (f *Fake) Remove(id EntryID) {}
func (f *Fake) Entry(id EntryID) Entry { return f.entries[id] }
"""


class CronTests(unittest.TestCase):
    def test_observer(self):
        if not shutil.which("go"):
            self.skipTest("requires Go 1.26")
        version = subprocess.check_output(
            ["go", "version"], text=True, timeout=5,
            env=dict(os.environ, GOTOOLCHAIN="local", GOTELEMETRY="off", GOENV="off"),
        )
        if "go1.26." not in version:
            self.skipTest("requires Go 1.26")

        cases = json.loads((EXAMPLE / "experiment.json").read_text())["cases"]
        inputs = {name: case["input"] for name, case in cases.items()}
        with tempfile.TemporaryDirectory() as directory:
            subject = Path(directory)
            (subject / "fake.go").write_text(FIXTURE)
            (subject / "ignored_test.go").write_text("must never be compiled")
            result = subprocess.run(
                [sys.executable, "-B", "driver.py", "--subject", directory],
                cwd=EXAMPLE, input=json.dumps(inputs), text=True,
                stdout=subprocess.PIPE, check=True, timeout=32,
            )
            self.assertEqual((subject / "fake.go").read_text(), FIXTURE)
            self.assertEqual(sorted(p.name for p in subject.iterdir()),
                             ["fake.go", "ignored_test.go"])

        records = json.loads(result.stdout)
        self.assertEqual(records.keys(), cases.keys())
        for record in records.values():
            self.assertEqual(set(record), {"events", "observed"})
            self.assertFalse(any("removed" in e for e in record["events"]))
            self.assertIn("other callback at 71", record["events"])
            self.assertEqual(record["observed"], {
                "main_count_at_60": 0, "main_minutes": [],
                "other_minutes": [71], "other_present_at_60": True,
            })
