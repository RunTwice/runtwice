"""Check the APScheduler probe without importing any external package."""

from datetime import datetime, timedelta
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

from examples.apscheduler import driver


class GapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        manifest = Path(driver.__file__).with_name("experiment.json")
        cls.cases = json.loads(manifest.read_text(encoding="utf-8"))["cases"]

    def test_boundary(self):
        inputs = self.cases["target"]["input"]
        self.assertEqual(inputs, {
            "now": "2026-03-08T01:59:59",
            "activation": "2026-03-08T03:00:00",
        })
        self.assertEqual(self.cases["target"]["failure"],
                         {"utc_seconds": 1.0, "wait_seconds": 3601.0})
        self.assertEqual(self.cases["target"]["required_order"],
                         self.cases["missed"]["required_order"])

    def test_observation_and_coverage(self):
        base = SimpleNamespace(datetime=datetime)
        samples = []

        class Recorder:
            def __init__(self, timezone):
                self.zone = timezone

            def add_jobstore(self, store):
                self.store = store

            def _process_jobs(self):
                first = base.datetime.now(self.zone)
                self.store.get_due_jobs(first)
                activation = self.store.get_next_run_time()
                samples.append((first, activation, base.datetime.now(self.zone)))
                return 17.5  # Sentinel to check that the driver forwards the result.

        for name, offsets in (("target", (-8, -7)), ("control", (-8, -8)),
                              ("missed", (-7, -7))):
            with self.subTest(name=name):
                case = self.cases[name]
                result = driver.observe(case["input"], base, Recorder, object)
                self.assertIs(base.datetime, datetime)
                start, end, reread = samples.pop()
                self.assertIs(start.tzinfo, end.tzinfo)
                self.assertEqual(start.tzinfo.key, "America/Los_Angeles")
                self.assertEqual(start, reread)
                self.assertEqual([start.utcoffset(), end.utcoffset()],
                                 [timedelta(hours=h) for h in offsets])
                self.assertEqual(end.timestamp() - start.timestamp(), 1.0)
                self.assertEqual(case["expected"], {"utc_seconds": 1.0, "wait_seconds": 1.0})
                self.assertEqual(result["observed"], {"utc_seconds": 1.0, "wait_seconds": 17.5})
                if name == "missed":
                    self.assertNotIn("offset-increased", result["events"])
                    self.assertEqual(result["events"], self.cases["control"]["required_order"])
                else:
                    self.assertEqual(result["events"], case["required_order"])

    def test_no_store_access_and_clock_cleanup(self):
        base = SimpleNamespace(datetime=datetime)

        class Idle:
            def __init__(self, timezone):
                self.zone = timezone

            def add_jobstore(self, store):
                pass

            def _process_jobs(self):
                base.datetime.now(self.zone)
                return None

        inputs = self.cases["target"]["input"]
        result = driver.observe(inputs, base, Idle, object)
        self.assertEqual(result["events"], ["clock-read", "wait-returned"])
        self.assertIsNone(result["observed"]["wait_seconds"])

        class Interrupted(Idle):
            def _process_jobs(self):
                raise RuntimeError("interrupted")

        with self.assertRaisesRegex(RuntimeError, "interrupted"):
            driver.observe(inputs, base, Interrupted, object)
        self.assertIs(base.datetime, datetime)
