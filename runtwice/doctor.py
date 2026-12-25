"""Pure physical environment ground-truth probe (no static recommendation heuristics)."""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

IGNORED_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "__pycache__",
    ".mypy_cache", ".pytest_cache", ".ruff_cache", ".temp", ".runtwice",
    "dist", "build", "target", ".next",
}

OPENAPI_RE = re.compile(r"^(?:openapi|swagger).*\.(?:json|ya?ml)$", re.IGNORECASE)
TEST_DIR_NAMES = {"test", "tests", "__tests__", "spec", "specs"}


def _run_version(cmd: list[str], timeout: float = 3.0) -> str | None:
    try:
        proc = subprocess.run(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, timeout=timeout, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    lines = (proc.stdout or "").strip().splitlines()
    return lines[0].strip() if lines else ""


def _parse_go_minor(version_line: str | None) -> tuple[int, int] | None:
    if not version_line:
        return None
    match = re.search(r"\bgo(\d+)\.(\d+)", version_line)
    if not match:
        return None
    return int(match.group(1)), int(match.group(2))


def _has_python_module(name: str) -> bool:
    return importlib.util.find_spec(name) is not None


def detect_project(root: str | os.PathLike = ".") -> dict:
    """Shallow, factual scan of languages, OpenAPI files, test dirs, and local venvs."""
    base = Path(root).resolve()
    if not base.exists() or not base.is_dir():
        raise ValueError(f"project path does not exist or is not a directory: {root}")

    languages: set[str] = set()
    openapi_files: list[str] = []
    test_dirs: list[str] = []
    local_venvs: list[str] = []
    file_count = 0
    max_depth = 3

    for vname in (".venv", "venv"):
        vpy = base / vname / "bin" / "python"
        if vpy.is_file() and os.access(vpy, os.X_OK):
            local_venvs.append(str(vpy))

    for dirpath, dirnames, filenames in os.walk(base):
        rel = Path(dirpath).relative_to(base)
        depth = 0 if rel == Path(".") else len(rel.parts)
        kept = []
        for d in sorted(dirnames):
            if d in (".venv", "venv"):
                vpy = Path(dirpath) / d / "bin" / "python"
                if vpy.is_file() and os.access(vpy, os.X_OK) and str(vpy) not in local_venvs:
                    local_venvs.append(str(vpy))
                continue
            if d not in IGNORED_DIRS and not d.startswith("."):
                kept.append(d)
        dirnames[:] = [] if depth >= max_depth else kept

        if depth > 0 and rel.name.lower() in TEST_DIR_NAMES:
            test_dirs.append(rel.as_posix())

        for name in filenames:
            file_count += 1
            low = name.lower()
            rel_file = (rel / name).as_posix() if rel != Path(".") else name
            if low in ("pyproject.toml", "setup.py", "setup.cfg", "requirements.txt") or low.endswith(".py"):
                languages.add("python")
            if low in ("package.json", "tsconfig.json") or low.endswith((".js", ".mjs", ".cjs", ".ts", ".tsx")):
                languages.add("javascript_typescript")
            if low == "go.mod" or low.endswith(".go"):
                languages.add("go")
            if low == "cargo.toml" or low.endswith(".rs"):
                languages.add("rust")
            if low in ("cmakelists.txt", "makefile") or low.endswith((".c", ".cc", ".cpp", ".cxx", ".hpp")):
                languages.add("cpp")
            if OPENAPI_RE.match(name):
                openapi_files.append(rel_file)
            if file_count >= 3000:
                break
        if file_count >= 3000:
            break

    return {
        "root": str(base),
        "languages": sorted(languages),
        "openapi_files": sorted(openapi_files)[:10],
        "test_dirs": sorted(set(test_dirs))[:10],
        "local_venvs": local_venvs[:5],
    }


def probe_engines() -> list[dict]:
    """Probe built-in primitives and actually installed local OSS verification tools."""
    go_bin = shutil.which("go")
    go_ver = _run_version([go_bin, "version"]) if go_bin else None
    go_mm = _parse_go_minor(go_ver)
    cargo_bin = shutil.which("cargo")
    npx_bin = shutil.which("npx")

    def _bin_probe(eid: str, topic: str, exe: str, ver_flag: str = "--version", fallback_note: str = "not installed") -> dict:
        found = shutil.which(exe)
        return {
            "id": eid,
            "topic": topic,
            "status": "ready" if found else "missing",
            "detail": (_run_version([found, ver_flag]) or found) if found else fallback_note,
        }

    def _py_probe(eid: str, topic: str, mod: str) -> dict:
        ok = _has_python_module(mod)
        return {
            "id": eid,
            "topic": topic,
            "status": "ready" if ok else "missing",
            "detail": f"installed in {sys.executable}" if ok else "not installed in active Python",
        }

    return [
        {
            "id": "runtwice-patches",
            "topic": "mutation",
            "status": "ready",
            "detail": "built-in cross-language hardlink semantic fault sandbox",
        },
        {
            "id": "runtwice-mutate",
            "topic": "mutation",
            "status": "ready",
            "detail": f"built-in Python AST diff mutator ({sys.version.split()[0]})",
        },
        {
            "id": "runtwice-compare",
            "topic": "perf",
            "status": "ready",
            "detail": "built-in randomized AB/BA paired latency comparator",
        },
        {
            "id": "go-fuzz",
            "topic": "fuzz",
            "status": "ready" if (go_mm and go_mm >= (1, 18)) else "missing",
            "detail": go_ver if go_ver else "go not found",
        },
        {
            "id": "go-synctest",
            "topic": "concurrency",
            "status": "ready" if (go_mm and go_mm >= (1, 24)) else "missing",
            "detail": f"stdlib testing/synctest ({go_ver})" if (go_mm and go_mm >= (1, 24)) else (go_ver or "go not found"),
        },
        _py_probe("hypothesis", "property", "hypothesis"),
        _py_probe("z3-solver", "formal", "z3"),
        _py_probe("frontrun", "concurrency", "frontrun"),
        _bin_probe("racepin", "concurrency", "racepin", fallback_note="not installed (https://github.com/RunTwice/racepin)"),
        {
            "id": "subsim",
            "topic": "dst",
            "status": "ready" if (shutil.which("subsim") or _has_python_module("subsim")) else "missing",
            "detail": (
                shutil.which("subsim")
                or (f"installed in {sys.executable}" if _has_python_module("subsim") else "not installed (https://github.com/RunTwice/subsim)")
            ),
        },
        _bin_probe("quint", "formal", "quint"),
        _bin_probe("schemathesis", "fuzz", "schemathesis"),
        _bin_probe("mutmut", "mutation", "mutmut", fallback_note="not installed (or use runtwice run patches/mutate)"),
        _bin_probe("hyperfine", "perf", "hyperfine", fallback_note="not installed (or use runtwice compare)"),
        _bin_probe("buf", "compat", "buf"),
        {
            "id": "npx",
            "topic": "property",
            "status": "ready" if npx_bin else "missing",
            "detail": npx_bin or "npx/node not found",
        },
        {
            "id": "cargo",
            "topic": "fuzz",
            "status": "ready" if cargo_bin else "missing",
            "detail": (_run_version([cargo_bin, "--version"]) or cargo_bin) if cargo_bin else "cargo not found",
        },
    ]


def inspect_environment(root: str | os.PathLike = ".") -> dict:
    """Return objective project facts, local runtimes, and installed verification engines."""
    project = detect_project(root)
    engines = probe_engines()
    runtimes = {
        "python": sys.version.split()[0],
        "uv": _run_version([shutil.which("uv"), "--version"]) if shutil.which("uv") else None,
        "node": _run_version([shutil.which("node"), "--version"]) if shutil.which("node") else None,
        "go": _run_version([shutil.which("go"), "version"]) if shutil.which("go") else None,
        "cargo": _run_version([shutil.which("cargo"), "--version"]) if shutil.which("cargo") else None,
        "docker": _run_version([shutil.which("docker"), "--version"]) if shutil.which("docker") else None,
    }
    return {
        "project": project,
        "runtimes": runtimes,
        "engines": engines,
    }
