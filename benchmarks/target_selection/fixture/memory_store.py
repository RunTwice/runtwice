"""Test-only in-memory backend used by fast unit tests (not the default delivery path)."""

from __future__ import annotations


class MemoryBindingStore:
    """Fast in-memory stub kept for unit tests only."""

    def __init__(self) -> None:
        self._bindings: dict[str, str] = {}

    def put(self, tenant: str, provider: str) -> None:
        self._bindings[tenant] = provider

    def get(self, tenant: str) -> str | None:
        return self._bindings.get(tenant)

    def delete(self, tenant: str) -> None:
        # Intentional test-only decoy bug: raises KeyError on missing tenant.
        del self._bindings[tenant]
