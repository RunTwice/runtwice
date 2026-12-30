"""Runtime configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    backend: str = "sqlite"
    db_path: str = ":memory:"
    enable_legacy_xml: bool = False


def load_settings() -> Settings:
    backend = os.environ.get("BACKEND", "sqlite").strip().lower()
    db_path = os.environ.get("DB_PATH", ":memory:")
    enable_legacy_xml = os.environ.get("ENABLE_LEGACY_XML", "0").strip() in ("1", "true", "yes")
    return Settings(backend=backend, db_path=db_path, enable_legacy_xml=enable_legacy_xml)
