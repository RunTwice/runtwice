"""In-memory reminder delivery and retry scheduling. No driver dependencies."""

from collections.abc import Awaitable, Callable

Action = Callable[[str], Awaitable[None]]


class TransientFailure(Exception):
    pass


class Scheduler:
    def __init__(self, send: Action, prepare_retry: Action,
                 observe: Callable[[str], None] = lambda name: None):
        self._send = send
        self._prepare_retry = prepare_retry
        self._observe = observe
        self._cancelled: set[str] = set()
        self._queue: list[str] = []

    def pending(self) -> tuple[str, ...]:
        return tuple(self._queue)

    async def cancel(self, reminder: str) -> None:
        self._cancelled.add(reminder)
        self._queue = [item for item in self._queue if item != reminder]

    async def deliver(self, reminder: str) -> None:
        if reminder in self._cancelled:
            return
        try:
            await self._send(reminder)
        except TransientFailure:
            self._observe("transient_failure")
            if reminder in self._cancelled:
                return
            self._observe("retry_decided")
            await self._prepare_retry(reminder)
            self._try_enqueue(reminder)

    def _try_enqueue(self, reminder: str) -> None:
        self._observe("enqueue_attempt")
        self._enqueue(reminder)

    def _enqueue(self, reminder: str) -> None:
        # No suspension between the final cancellation check and queue mutation.
        if reminder not in self._cancelled:
            self._queue.append(reminder)
