"""Exercise both experiment drivers directly, independently of verification."""
import asyncio
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from examples.modulesim import driver as modulesim
from examples.racekit import driver as racekit
from runtwice.order import EventOrder

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
RACE = EXAMPLES / "racekit"
MODULE = EXAMPLES / "modulesim"


def cases(directory):
    experiment = json.loads((directory / "experiment.json").read_text(encoding="utf-8"))
    return experiment["cases"]


def inputs(directory):
    return {key: case["input"] for key, case in cases(directory).items()}


def invoke(directory, *args, batch=None):
    return subprocess.run(
        [sys.executable, "-B", directory / "driver.py", *args],
        cwd=directory, input=json.dumps(batch), capture_output=True, text=True, timeout=45,
    )


def covers(events, required):
    remaining = iter(events)
    return bool(required) and all(name in remaining for name in required)


class DriverTests(unittest.TestCase):
    def replay(self, directory, side, batch):
        result = invoke(directory, "--subject", directory / side, batch=batch)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        reports = json.loads(result.stdout)
        self.assertEqual(set(reports), set(batch))
        for report in reports.values():
            self.assertEqual(set(report), {"events", "observed"})
        return reports

    def check_matrix(self, directory, side, reports):
        contract = cases(directory)
        self.assertEqual(contract["missed"]["required_order"], contract["target"]["required_order"])
        for key, report in reports.items():
            with self.subTest(directory=directory.name, side=side, case=key):
                case = contract[key]
                self.assertEqual(covers(report["events"], case["required_order"]), key != "missed")
                field = "failure" if key == "target" and side == "before" else "expected"
                self.assertEqual(report["observed"], case[field])

    def test_queue(self):
        ordinary = ["send_started", "transient_failure", "retry_decided", "enqueue_attempt"]
        target = ordinary[:-1] + ["cancel_completed", "enqueue_attempt"]
        missed = ["send_started", "cancel_completed", "transient_failure"]
        for side in ("before", "after"):
            reports = self.replay(RACE, side, inputs(RACE))
            self.check_matrix(RACE, side, reports)
            self.assertEqual(reports["target"]["events"], target)
            self.assertEqual(reports["control"]["events"], ordinary)
            self.assertEqual(reports["missed"]["events"], missed)
            for key, report in reports.items():
                queued = key == "control" or (key == "target" and side == "before")
                self.assertEqual(report["observed"], {"pending": ["dentist-17"] if queued else []})

    def test_queue_follows_input(self):
        batch = inputs(RACE)
        batch["target"], batch["control"] = batch["control"], batch["target"]
        batch["target"]["reminder"] = "appointment-2"
        reports = self.replay(RACE, "after", batch)
        self.assertEqual(reports["target"]["observed"], {"pending": ["appointment-2"]})
        self.assertIn("cancel_completed", reports["control"]["events"])

    def test_timeline(self):
        renewed = {"10": True, "19": True, "20": False}
        for side in ("before", "after"):
            reports = self.replay(MODULE, side, inputs(MODULE))
            self.check_matrix(MODULE, side, reports)
            self.assertEqual(reports["control"]["observed"], {"9": True, "10": False})
            self.assertEqual(reports["missed"]["observed"], renewed)
            self.assertIn("initial_timer_dropped", reports["missed"]["events"])
            self.assertNotIn("initial_timer_fired", reports["missed"]["events"])
            target = reports["target"]
            self.assertEqual(target["observed"], renewed if side == "after" else dict.fromkeys(renewed, False))
            self.assertTrue(all(type(value) is bool for value in target["observed"].values()))
            required = cases(MODULE)["target"]["required_order"]
            for milestone in ("renewed_before_expiry", "initial_timer_fired", "renewal_timer_fired",
                              "sample_at_renewed_expiry"):
                partial = target["events"].copy()
                partial.remove(milestone)
                self.assertFalse(covers(partial, required))
            self.assertFalse(covers(target["events"][::-1], required))

    def test_earlier_renewal_one_temporary_build_per_batch(self):
        batch = inputs(MODULE)
        batch["target"]["operations"][1] = ["advance", 5]
        batch["target"], batch["missed"] = batch["missed"], batch["target"]
        for side in ("before", "after"):
            with patch.object(modulesim.subprocess, "run", wraps=subprocess.run) as run:
                reports = modulesim.run_batch(MODULE / side, batch)
            commands = [call.args[0] for call in run.call_args_list]
            self.assertEqual(len(commands), 4)
            self.assertEqual(commands[0][0], "g++")
            binary = commands[0][-1]
            self.assertEqual(commands[1:], [[binary]] * 3)
            self.assertFalse(binary.parent.exists())
            reports["target"], reports["missed"] = reports["missed"], reports["target"]
            self.check_matrix(MODULE, side, reports)

    def test_renewal_at_deadline_is_too_late_for_target(self):
        batch = inputs(MODULE)
        ops = batch["target"]["operations"]
        ops[1:4] = [["advance", 10], ["renew", 20]]
        report = self.replay(MODULE, "after", batch)["target"]
        case = cases(MODULE)["target"]
        self.assertEqual(report["observed"], case["expected"])
        self.assertIn("renewed", report["events"])
        self.assertFalse(covers(report["events"], case["required_order"]))

    def test_failed_replay_removes_build(self):
        error = subprocess.CalledProcessError(1, "replay")
        with patch.object(modulesim.subprocess, "run", side_effect=[None, error]) as run:
            with self.assertRaises(subprocess.CalledProcessError):
                modulesim.run_batch(MODULE / "before", inputs(MODULE))
        self.assertFalse(run.call_args_list[0].args[0][-1].parent.exists())
        build, replay = run.call_args_list
        from runtwice import TIMEOUT
        self.assertLess(build.kwargs["timeout"] + 3 * replay.kwargs["timeout"], TIMEOUT)

    def test_cannot_advance_past_pending_timer(self):
        batch = inputs(MODULE)
        batch["target"]["operations"][1] = ["advance", 11]
        result = invoke(MODULE, "--subject", MODULE / "before", batch=batch)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertIn("invalid operation or timer state", result.stderr)

    def test_bad_arguments_and_batches(self):
        for directory in (RACE, MODULE):
            for args, batch in [(("--variant", "before"), inputs(directory)),
                                (("--subject", directory / "after"), {}),
                                (("--subject", directory / "missing"), inputs(directory))]:
                result = invoke(directory, *args, batch=batch)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertTrue(result.stderr)


class CooperativeTests(unittest.IsolatedAsyncioTestCase):
    async def test_other_scenario(self):
        order = EventOrder()

        async def publish():
            await order.wait("approved")
            order.mark("published")

        task = asyncio.create_task(publish())
        try:
            order.mark("drafted")
            order.mark("approved")
            await task
            self.assertTrue(order.saw("drafted", "published"))
            self.assertFalse(order.saw("published", "approved"))
            self.assertFalse(order.saw("drafted", "deleted"))
            self.assertFalse(order.saw())
            with self.assertRaises(ValueError):
                order.mark("approved")
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    async def test_missing_signal(self):
        with self.assertRaisesRegex(TimeoutError, "absent"):
            await EventOrder(timeout=0.01).wait("absent")

    async def test_late_acknowledgment_misses_order(self):
        subject = racekit.load_subject(RACE / "after")

        class EarlyAttempt(subject.Scheduler):
            async def cancel(self, reminder):
                self._try_enqueue(reminder)
                await super().cancel(reminder)

            async def deliver(self, reminder):
                self._observe("send_started")
                self._observe("transient_failure")
                self._observe("retry_decided")

        subject.Scheduler = EarlyAttempt
        case = cases(RACE)["target"]
        report = await racekit.run(subject, case["input"])
        self.assertEqual(report["observed"], case["expected"])
        self.assertFalse(covers(report["events"], case["required_order"]))

    async def test_dropped_retry_is_visible(self):
        subject = racekit.load_subject(RACE / "after")

        class DropsRetries(subject.Scheduler):
            def _enqueue(self, reminder):
                pass

        subject.Scheduler = DropsRetries
        case = cases(RACE)["control"]
        report = await racekit.run(subject, case["input"])
        self.assertTrue(covers(report["events"], case["required_order"]))
        self.assertEqual(report["observed"], {"pending": []})
        self.assertNotEqual(report["observed"], case["expected"])

    async def test_cancel_error_cleans_up_waiting_delivery(self):
        subject = racekit.load_subject(RACE / "after")

        class BrokenCancel(subject.Scheduler):
            async def cancel(self, reminder):
                raise RuntimeError("cancel failed")

        subject.Scheduler = BrokenCancel
        initial = asyncio.all_tasks()
        with self.assertRaisesRegex(RuntimeError, "cancel failed"):
            await racekit.run(subject, inputs(RACE)["target"])
        self.assertEqual(asyncio.all_tasks(), initial)
