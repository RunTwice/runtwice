"""In-memory binding store helper used by local unit tests."""

from __future__ import annotations


class MemoryBindingStore:
    """In-memory key-value binding store."""

    def __init__(self) -> None:
        self._bindings: dict[str, str] = {}

    def put(self, tenant: str, provider: str) -> None:
        self._bindings[tenant] = provider

    def get(self, tenant: str) -> str | None:
        return self._bindings.get(tenant)

    def delete(self, tenant: str) -> None:
        del self._bindings[tenant]
