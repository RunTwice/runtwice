"""Observe a single key through the subject's public cache API."""

import argparse
import asyncio
import importlib.util
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from runtwice.schedule import Schedule


class OldFailure(Exception):
    pass


def load_subject(root):
    path = root / "async_lru" / "__init__.py"
    spec = importlib.util.spec_from_file_location("async_lru", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    # Compile the supplied bytes directly, bypassing even pre-existing bytecode.
    exec(compile(path.read_bytes(), str(path), "exec"), module.__dict__)
    return module.alru_cache


async def probe(alru_cache, key, fail):
    order = Schedule("load_1")
    calls = 0

    @alru_cache()
    async def load(item):
        nonlocal calls
        calls += 1
        number = calls
        if number == 1 and fail is not None:
            await order.pause("load_1")
            order.mark("old_raising")
            raise OldFailure
        order.mark(f"load_{number}")
        return f"{item}-{number}"

    async def finish_old(task):
        order.release("load_1")
        try:
            await asyncio.wait_for(task, order.timeout)
        except OldFailure:
            order.mark("old_failure_received")
        else:
            order.mark("old_returned")

    try:
        if fail is None:
            await asyncio.wait_for(load(key), order.timeout)
            order.mark("first_returned")
        else:
            async with order.worker(load(key)) as old:
                await order.wait("load_1")
                if load.cache_invalidate(key):
                    order.mark("invalidated")
                if fail == "before_replacement":
                    await finish_old(old)
                await asyncio.wait_for(load(key), order.timeout)
                order.mark("replacement_returned")
                if fail == "after_replacement":
                    await finish_old(old)

        order.mark("reread")
        value = await asyncio.wait_for(load(key), order.timeout)
        order.mark("returned")
        return {"events": order.events, "observed": {"calls": calls, "value": value}}
    finally:
        await asyncio.wait_for(load.cache_close(), order.timeout)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--subject", type=Path, required=True)
    cache = load_subject(parser.parse_args().subject)
    inputs = json.load(sys.stdin)
    json.dump({name: asyncio.run(probe(cache, **params))
               for name, params in inputs.items()}, sys.stdout)


if __name__ == "__main__":
    main()
