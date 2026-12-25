"""Check the frozen calendar contract independently of Go and robfig."""

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import unittest
from zoneinfo import ZoneInfo


MANIFEST = Path(__file__).resolve().parents[1] / "examples/multica-calendar/experiment.json"
CASES = json.loads(MANIFEST.read_text(encoding="utf-8"))["cases"]
MINUTE = timedelta(minutes=1)


def instant(value):
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def next_quarter_at_three(after, zone):
    """Search only the next 15 UTC minute boundaries for these short probes."""
    candidate = after.replace(second=0, microsecond=0)
    for _ in range(15):
        candidate += MINUTE
        local = candidate.astimezone(zone)
        if local.hour == 3 and local.minute % 15 == 0:
            return candidate
    raise ValueError("no match within 15 minutes")


class CalendarTests(unittest.TestCase):
    def test_expected_instants(self):
        for name, case in CASES.items():
            with self.subTest(name=name):
                data = case["input"]
                self.assertEqual(data["cron"], "*/15 3 * * *")
                self.assertEqual(data["zone"], "Pacific/Chatham")
                after = instant(data["after"])
                result = next_quarter_at_three(after, ZoneInfo(data["zone"]))
                self.assertEqual(case["expected"]["next"], result.strftime("%Y-%m-%dT%H:%M:%SZ"))
                self.assertIs(case["expected"]["strictly_after"], result > after)

    def test_overlap_and_failure(self):
        zone = ZoneInfo("Pacific/Chatham")
        times = {name: instant(case["input"]["after"]) for name, case in CASES.items()}
        self.assertEqual(times["target"], instant("2026-04-04T14:10:00Z"))
        self.assertEqual(times["missed"], times["target"] - timedelta(hours=1))
        self.assertEqual(times["control"], times["target"] + timedelta(days=1))
        for name, value in times.items():
            local = value.astimezone(zone)
            self.assertEqual((local.hour, local.minute), (2, 55))
            self.assertEqual(local.fold, int(name == "target"))
            alternate = local.replace(fold=1 - local.fold)
            self.assertEqual(local.utcoffset() == alternate.utcoffset(), name == "control")
        failure = CASES["target"]["failure"]
        wrong = instant(failure["next"])
        right = instant(CASES["target"]["expected"]["next"])
        self.assertEqual(right - wrong, timedelta(hours=1))
        self.assertLess(wrong, times["target"])
        self.assertIs(failure["strictly_after"], False)
        self.assertEqual(wrong.astimezone(zone).replace(tzinfo=None),
                         right.astimezone(zone).replace(tzinfo=None))
        self.assertEqual(CASES["target"]["required_order"], CASES["missed"]["required_order"])

    def test_strict_search_and_bound(self):
        self.assertEqual(next_quarter_at_three(instant("2026-04-04T14:15:00Z"), ZoneInfo("Pacific/Chatham")),
                         instant("2026-04-04T14:30:00Z"))
        with self.assertRaises(ValueError):
            next_quarter_at_three(instant("2026-04-04T14:15:00Z"), timezone.utc)
