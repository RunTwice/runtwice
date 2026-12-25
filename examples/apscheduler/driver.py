"""Observe one APScheduler scheduling pass per local time pair."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from unittest.mock import patch
from zoneinfo import ZoneInfo


def observe(inputs, base, scheduler_type, store_type):
    zone = ZoneInfo("America/Los_Angeles")
    start = datetime.fromisoformat(inputs["now"]).replace(tzinfo=zone)
    activation = datetime.fromisoformat(inputs["activation"]).replace(tzinfo=zone)
    elapsed = activation.astimezone(timezone.utc) - start.astimezone(timezone.utc)
    events = []

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            if tz is not zone:
                raise ValueError("Unexpected scheduler timezone")
            events.append("clock-reread" if "clock-read" in events else "clock-read")
            return start

    class Store(store_type):
        def get_due_jobs(self, now):
            self.queried_at = now
            events.append("due-query")
            return []

        def get_next_run_time(self):
            events.append("activation-returned")
            if self.queried_at.tzinfo is activation.tzinfo:
                offset = self.queried_at.utcoffset()
                if activation.utcoffset() > offset:
                    events.append("offset-increased")
                elif activation.utcoffset() == offset:
                    events.append("offset-unchanged")
            return activation

    scheduler = scheduler_type(timezone=zone)
    scheduler.add_jobstore(Store())
    with patch.object(base, "datetime", Clock):
        wait = scheduler._process_jobs()
    events.append("wait-returned")
    return {
        "events": events,
        "observed": {"utc_seconds": elapsed.total_seconds(), "wait_seconds": wait},
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--subject", required=True, type=Path)
    src = parser.parse_args().subject.resolve() / "src"
    sys.path.insert(0, str(src))
    from apscheduler.jobstores.memory import MemoryJobStore
    from apscheduler.schedulers import base
    from apscheduler.schedulers.blocking import BlockingScheduler

    if Path(base.__file__).resolve() != src / "apscheduler/schedulers/base.py":
        raise ImportError("Scheduler did not load from the supplied subject")

    cases = json.load(sys.stdin)
    json.dump({
        name: observe(inputs, base, BlockingScheduler, MemoryJobStore)
        for name, inputs in cases.items()
    }, sys.stdout, allow_nan=False)


if __name__ == "__main__":
    main()
