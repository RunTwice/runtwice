"""Run cooperative reminder deliveries against one local scheduler."""
import argparse
import asyncio
import importlib.util
import json
from pathlib import Path
import sys

# Direct script execution puts the experiment directory on sys.path.
if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from runtwice.order import EventOrder


def load_subject(directory):
    spec = importlib.util.spec_from_file_location("scheduler", directory / "scheduler.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


async def run(subject, inputs):
    if set(inputs) != {"reminder", "cancel_after"}:
        raise ValueError("expected reminder and cancel_after")
    reminder = inputs["reminder"]
    cancel_at = inputs["cancel_after"]
    if not isinstance(reminder, str) or not reminder:
        raise ValueError("invalid reminder")
    if cancel_at not in (None, "send_started", "retry_decided"):
        raise ValueError("invalid cancellation checkpoint")
    order = EventOrder()

    async def send(item):
        order.mark("send_started")
        if cancel_at == "send_started":
            await order.wait("cancel_completed")
        raise subject.TransientFailure(item)

    async def prepare_retry(item):
        if cancel_at == "retry_decided":
            await order.wait("cancel_completed")

    scheduler = subject.Scheduler(send, prepare_retry, order.mark)

    async def cancel():
        if cancel_at is not None:
            await order.wait(cancel_at)
            await scheduler.cancel(reminder)
            order.mark("cancel_completed")

    tasks = [asyncio.create_task(scheduler.deliver(reminder)),
             asyncio.create_task(cancel())]
    try:
        await asyncio.wait_for(asyncio.gather(*tasks), timeout=3)
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    return {"events": list(order.events), "observed": {"pending": list(scheduler.pending())}}


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--subject", required=True, type=Path)
    args = parser.parse_args()
    try:
        batch = json.load(sys.stdin.buffer)
        if not isinstance(batch, dict) or set(batch) != {"target", "control", "missed"}:
            raise ValueError("expected three cases")
        subject = load_subject(args.subject)
        results = {key: asyncio.run(run(subject, inputs)) for key, inputs in batch.items()}
        print(json.dumps(results))
    except Exception as exc:
        sys.exit(f"racekit: {type(exc).__name__}: {exc}")


if __name__ == "__main__":
    main()
