"""Model-routing service backed by SQLite."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from config import Settings, load_settings


@dataclass(frozen=True)
class DispatchResult:
    tenant: str
    provider: str
    request_id: str
    billed_provider: str


class RoutingService:
    """SQLite-backed routing service with an in-process dispatch cache."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or load_settings()
        self.conn = sqlite3.connect(self.settings.db_path)
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS bindings (
                tenant TEXT PRIMARY KEY,
                provider TEXT NOT NULL
            )
            """
        )
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS usage_log (
                request_id TEXT PRIMARY KEY,
                tenant TEXT NOT NULL,
                provider TEXT NOT NULL
            )
            """
        )
        self.conn.commit()
        self._cache: dict[str, str] = {}
        self.outgoing_calls: list[DispatchResult] = []

    def get_committed_binding(self, tenant: str) -> str | None:
        row = self.conn.execute(
            "SELECT provider FROM bindings WHERE tenant = ?",
            (tenant,),
        ).fetchone()
        return row[0] if row else None

    def update_binding(self, tenant: str, provider: str, *, fail_after_write: bool = False) -> None:
        """Update tenant routing binding and persist to SQLite."""
        self._cache[tenant] = provider
        cur = self.conn.cursor()
        try:
            cur.execute("BEGIN")
            cur.execute(
                """
                INSERT INTO bindings (tenant, provider) VALUES (?, ?)
                ON CONFLICT(tenant) DO UPDATE SET provider = excluded.provider
                """,
                (tenant, provider),
            )
            if fail_after_write or not provider.strip():
                raise ValueError("binding validation failed after write")
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

    def dispatch_request(self, tenant: str, request_id: str) -> DispatchResult:
        """Route a request to the effective provider and record usage."""
        provider = self._cache.get(tenant) or self.get_committed_binding(tenant)
        if provider is None:
            raise LookupError(f"no binding for tenant {tenant!r}")
        result = DispatchResult(
            tenant=tenant,
            provider=provider,
            request_id=request_id,
            billed_provider=provider,
        )
        self.record_usage_idempotent(request_id, tenant, provider)
        self.outgoing_calls.append(result)
        return result

    def record_usage_idempotent(self, request_id: str, tenant: str, provider: str) -> bool:
        """Record usage entry for a request."""
        cur = self.conn.execute(
            "INSERT OR IGNORE INTO usage_log (request_id, tenant, provider) VALUES (?, ?, ?)",
            (request_id, tenant, provider),
        )
        self.conn.commit()
        return cur.rowcount == 1

    def count_usage(self, request_id: str | None = None) -> int:
        if request_id is None:
            row = self.conn.execute("SELECT COUNT(*) FROM usage_log").fetchone()
        else:
            row = self.conn.execute(
                "SELECT COUNT(*) FROM usage_log WHERE request_id = ?",
                (request_id,),
            ).fetchone()
        return int(row[0])

    def export_legacy_xml(self, tenant: str) -> str:
        """Render tenant binding in legacy XML format when enabled."""
        if not self.settings.enable_legacy_xml:
            raise RuntimeError("legacy XML export is disabled")
        provider = self.get_committed_binding(tenant) or ""
        return f"<binding tenant=\"{tenant}\" provider=\"{provider}\"/>"

    def close(self) -> None:
        self.conn.close()
