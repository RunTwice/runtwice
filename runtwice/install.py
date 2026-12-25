"""Install or check the lightweight RunTwice skill across coding agent clients."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

_REPO_SKILL = Path(__file__).resolve().parent.parent / "skills" / "runtwice" / "SKILL.md"
_PKG_SKILL = Path(__file__).resolve().parent / "SKILL.md"
SKILL_SOURCE = _REPO_SKILL if _REPO_SKILL.is_file() else _PKG_SKILL

CLIENTS = ("project", "codex", "claude", "gemini")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def resolve_destination(
    client: str = "project",
    target_dir: str | os.PathLike | None = None,
    cwd: str | os.PathLike = ".",
) -> Path:
    if target_dir is not None:
        return Path(target_dir).expanduser().resolve() / "SKILL.md"
    if client == "project":
        return Path(cwd).resolve() / ".agents" / "skills" / "runtwice" / "SKILL.md"
    home = Path.home()
    if client == "codex":
        return home / ".codex" / "skills" / "runtwice" / "SKILL.md"
    if client == "claude":
        return home / ".claude" / "skills" / "runtwice" / "SKILL.md"
    if client == "gemini":
        return home / ".gemini" / "skills" / "runtwice" / "SKILL.md"
    raise ValueError(f"unsupported client {client!r}; choose from: {', '.join(CLIENTS)}")


def setup_skill(
    client: str = "project",
    target_dir: str | os.PathLike | None = None,
    cwd: str | os.PathLike = ".",
    dry_run: bool = False,
    check_only: bool = False,
) -> dict:
    """Install, dry-run, or verify the lightweight SKILL.md."""
    if not SKILL_SOURCE.is_file():
        raise FileNotFoundError(f"source skill not found: {SKILL_SOURCE}")
    source_bytes = SKILL_SOURCE.read_bytes()
    source_hash = _sha256(source_bytes)
    dest = resolve_destination(client=client, target_dir=target_dir, cwd=cwd)

    exists = dest.is_file()
    dest_hash = _sha256(dest.read_bytes()) if exists else None
    up_to_date = exists and dest_hash == source_hash

    if check_only:
        return {
            "action": "check",
            "client": client if target_dir is None else "custom",
            "destination": str(dest),
            "installed": exists,
            "up_to_date": up_to_date,
            "source_sha256": source_hash,
            "installed_sha256": dest_hash,
        }

    if dry_run:
        return {
            "action": "dry_run",
            "client": client if target_dir is None else "custom",
            "destination": str(dest),
            "would_write": not up_to_date,
            "source_sha256": source_hash,
        }

    dest.parent.mkdir(parents=True, exist_ok=True)
    if not up_to_date:
        dest.write_bytes(source_bytes)
    return {
        "action": "installed" if not up_to_date else "unchanged",
        "client": client if target_dir is None else "custom",
        "destination": str(dest),
        "installed": True,
        "up_to_date": True,
        "source_sha256": source_hash,
    }
