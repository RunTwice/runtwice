"""Schedule checks and an offline driver test with tiny synthetic subjects."""

import asyncio
from pathlib import Path
import tempfile
import unittest

from runtwice import verify
from runtwice.schedule import Schedule


class ScheduleTests(unittest.IsolatedAsyncioTestCase):
    async def test_release_in_order(self):
        order = Schedule("ready", "loaded")

        async def run():
            await order.pause("ready")
            order.mark("working")
            await order.pause("loaded")
            order.mark("finished")

        async with order.worker(run()) as task:
            await order.wait("ready")
            self.assertEqual(order.events, ("ready",))
            order.release("ready")
            await order.wait("loaded")
            self.assertEqual(order.events, ("ready", "working", "loaded"))
            order.release("loaded")
            await asyncio.wait_for(task, order.timeout)
        self.assertTrue(order.saw("ready", "loaded", "finished"))

    async def test_invalid_sequence(self):
        for names in [(), (" ",), ("one", "one")]:
            with self.assertRaises(ValueError):
                Schedule(*names)
        order = Schedule("one", "two")
        with self.assertRaises(ValueError):
            order.release("one")
        with self.assertRaises(ValueError):
            await order.pause("two")
        self.assertEqual(order.events, ())

    async def test_missing_arrival_and_release(self):
        order = Schedule("start", timeout=0.02)
        with self.assertRaisesRegex(TimeoutError, "missing checkpoint"):
            await order.wait("start")
        with self.assertRaisesRegex(TimeoutError, "unreleased gate"):
            await order.pause("start")
        with self.assertRaises(ValueError):
            order.release("start")
        self.assertEqual(order.events, ("start",))

    async def test_controller_error_drains_worker(self):
        order = Schedule("blocked")

        async def run():
            try:
                await order.pause("blocked")
            finally:
                order.mark("cleaned")

        with self.assertRaisesRegex(RuntimeError, "stop"):
            async with order.worker(run()) as task:
                await order.wait("blocked")
                raise RuntimeError("stop")
        self.assertTrue(task.cancelled())
        self.assertEqual(order.events, ("blocked", "cleaned"))
        with self.assertRaises(ValueError):
            order.release("blocked")


# A one-slot memoizer for the driver's single key. A failed computation
# either resets the slot or leaves the last successful value intact.
SUBJECT = """
def alru_cache():
    def wrap(compute):
        occupied = False
        value = None

        def discard(key):
            nonlocal occupied, value
            was_occupied = occupied
            occupied = False
            value = None
            return was_occupied

        async def read(key):
            nonlocal occupied, value
            if value is None:
                occupied = True
                try:
                    value = await compute(key)
                except Exception:
                    {on_error}
                    raise
            return value

        async def close():
            discard(None)

        read.cache_invalidate = discard
        read.cache_close = close
        return read
    return wrap
"""


class DriverTests(unittest.TestCase):
    def test_synthetic_pair(self):
        experiment = Path(__file__).resolve().parents[1] / "examples" / "async-lru"
        with tempfile.TemporaryDirectory() as tmp:
            roots = [Path(tmp) / name for name in ("pear", "lime")]
            for root, action in zip(roots, ("discard(key)", "pass")):
                package = root / "async_lru"
                package.mkdir(parents=True)
                (package / "__init__.py").write_text(
                    SUBJECT.format(on_error=action), encoding="utf-8")
            report = verify(experiment, *roots)

        self.assertTrue(report["ok"], report["errors"])
        cases = report["cases"]
        self.assertEqual(cases["target"]["before"]["events"][-3:],
                         ["reread", "load_3", "returned"])
        self.assertEqual(cases["target"]["after"]["observed"]["calls"], 2)
        for side in ("before", "after"):
            self.assertEqual(cases["control"][side]["observed"]["calls"], 1)
            missed = cases["missed"][side]
            self.assertEqual(missed["verdict"], "inconclusive")
            events = missed["events"]
            self.assertLess(events.index("old_failure_received"), events.index("load_2"))
