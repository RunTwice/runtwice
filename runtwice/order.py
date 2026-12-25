"""One-shot named checkpoints for tasks on a single event loop."""

import asyncio


class EventOrder:
    def __init__(self, timeout: float = 1.0):
        self.timeout = timeout
        self._signals: dict[str, asyncio.Event] = {}
        self._events: list[str] = []

    @property
    def events(self) -> tuple[str, ...]:
        return tuple(self._events)

    def _signal(self, name: str) -> asyncio.Event:
        return self._signals.setdefault(name, asyncio.Event())

    def mark(self, name: str) -> None:
        signal = self._signal(name)
        if signal.is_set():
            raise ValueError(f"duplicate checkpoint: {name}")
        self._events.append(name)
        signal.set()

    async def wait(self, name: str) -> None:
        try:
            await asyncio.wait_for(self._signal(name).wait(), self.timeout)
        except asyncio.TimeoutError as exc:
            raise TimeoutError(f"missing checkpoint: {name}") from exc

    def saw(self, *names: str) -> bool:
        """Check for a nonempty ordered subsequence, allowing unrelated events."""
        remaining = iter(self._events)
        return bool(names) and all(name in remaining for name in names)
