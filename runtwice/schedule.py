"""One-shot gates for cooperating coroutines on one event loop."""

import asyncio
import math
from contextlib import asynccontextmanager

from .order import EventOrder


class Schedule(EventOrder):
    """Pause workers at named gates in order. Releases never count as evidence."""

    def __init__(self, *gates: str, timeout: float = 1.0):
        if not gates or any(not isinstance(g, str) or not g.strip() for g in gates):
            raise ValueError("supply nonblank gate names")
        if len(set(gates)) != len(gates):
            raise ValueError("duplicate gate")
        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("timeout must be positive and finite")
        super().__init__(timeout)
        self._remaining = iter(gates)
        self._next = next(self._remaining)
        self._paused = {}

    async def pause(self, name: str) -> None:
        """Record arrival, then wait for an explicit release by the controller."""
        if name != self._next or self._paused:
            raise ValueError(f"unexpected gate: {name}")
        gate = asyncio.Event()
        self.mark(name)
        self._paused[name] = gate
        try:
            await asyncio.wait_for(gate.wait(), self.timeout)
        except asyncio.TimeoutError as exc:
            raise TimeoutError(f"unreleased gate: {name}") from exc
        finally:
            self._paused.pop(name, None)

    def release(self, name: str) -> None:
        gate = self._paused.pop(name, None)
        if gate is None:
            raise ValueError(f"no worker paused at: {name}")
        self._next = next(self._remaining, None)
        gate.set()

    @asynccontextmanager
    async def worker(self, coroutine):
        """Yield a task for the caller to await and drain it even on early exit."""
        task = asyncio.create_task(coroutine)
        try:
            yield task
        finally:
            if not task.done():
                task.cancel()
            await asyncio.wait_for(asyncio.gather(task, return_exceptions=True),
                                   self.timeout)
