"""Isolated, zero-dependency cross-language semantic fault patch sandbox."""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from ._process import stop_command

LINKED_DEP_DIRS = {"node_modules", ".venv", "venv"}

EXCLUDED_DIRS = {
    ".git", ".hg", ".svn", "__pycache__",
    ".mypy_cache", ".pytest_cache", ".ruff_cache", ".runtwice", ".temp",
    "dist", "build", "target",
} | LINKED_DEP_DIRS

_COMPILE_ERROR_PATTERNS = (
    re.compile(r"\[build failed\]|\[setup failed\]"),
    re.compile(r"error obtaining VCS status:|Use -buildvcs=false"),
    re.compile(r"declared and not used:|imported and not used:"),
    re.compile(r"\bundefined:\s*\S+|cannot use .+ as .+ in"),
    re.compile(r"\bsyntax error:"),
    re.compile(r"error\[E\d{4}\]:|could not compile\s+`"),
    re.compile(r"\b(?:SyntaxError|IndentationError|TabError):"),
    re.compile(r"error TS\d{4}:|Transform failed with"),
    re.compile(r"\.(?:c|cc|cpp|cxx|h|hpp):\d+:\d*:?\s*error:|undefined reference to\s"),
)

_FAILING_TEST_PATTERNS = (
    re.compile(r"SUMMARY:\s+(?:AddressSanitizer|UndefinedBehaviorSanitizer|LeakSanitizer|ThreadSanitizer):.*"),
    re.compile(r"^.+:\d+:\S+:FAIL(?::|$)"),  # C Unity test framework
    re.compile(r"^--- FAIL:\s+(\S+.*)"),
    re.compile(r"^FAILED\s+.+::\S+"),  # pytest node ID
    re.compile(r"^FAIL:\s+(\S+\s*\(.+\))"),  # unittest assertion, not a setup ERROR
    re.compile(r"^test\s+(\S+)\s+\.\.\.\s+FAILED"),
    re.compile(r"^[×✕]\s+\S+"),  # Node's ✖ also marks module load errors.
    re.compile(r"^\[\s*FAILED\s*\]\s+(?:\w+/)*\w+\.\w+(?:/\w+)*(?=[,\s]|$)"),  # GoogleTest
    re.compile(r"^AssertionError(?:$|:|\s+\[ERR_ASSERTION\])"),
)
_ANSI_COLOR = re.compile(r"\x1b\[[0-9;]*m")
_UNITTEST_NO_RESULT = re.compile(r"^(?:Ran\s+0\s+tests?\b|ERROR:\s+(?:setUp|tearDown)(?:Class|Module)\b)")
_TAP_RESULT = re.compile(r"^(?:not )?ok\s+\d+\b")
_NODE_DEFERRED = re.compile(r"\s+#\s*(?:TODO|SKIP)\b", re.IGNORECASE)
_TAP_TEST_FAILURE = re.compile(r"""^failureType:\s*['"]?testCodeFailure['"]?$""")
_TAP_ASSERTION = re.compile(r"""^(?:code:\s*['"]?ERR_ASSERTION|name:\s*['"]?AssertionError)['"]?$""")
_UNATTRIBUTED_ROOT_RE = re.compile(
    r"(?:Cannot find module|MODULE_NOT_FOUND|"
    r"^(?:Error|TypeError|ReferenceError|SyntaxError|RangeError|ModuleNotFoundError|ImportError|OSError|RuntimeError):|"
    r"panic:|fatal:|Traceback \(most recent call last\))"
)
_NOISE_TAIL_RE = re.compile(
    r"^(?:Node\.js v\d+|at\s+\S+.*:\d+:\d+|#\s*(?:duration_ms|tests|pass|fail)\b|[⎯─━=\-_*~•·|]+)"
)


def _classify_failure(out: str, err: str, returncode: int) -> tuple[str, str]:
    """Distinguish compile/build/syntax errors from real test failures to prevent false kills."""
    combined = _ANSI_COLOR.sub("", "\n".join(part for part in (out, err) if part))
    lines = [ln.strip() for ln in combined.splitlines() if ln.strip()]
    for idx, ln in enumerate(lines):
        if any(pat.search(ln) for pat in _COMPILE_ERROR_PATTERNS):
            if idx > 0 and (
                "[build failed]" in ln
                or "[setup failed]" in ln
                or "Use -buildvcs=false" in ln
                or ln.startswith("could not compile")
            ):
                return "compile_error", f"{lines[idx - 1]} | {ln}"[:300]
            if ln.startswith("error obtaining VCS status:") and idx + 1 < len(lines):
                return "compile_error", f"{ln} | {lines[idx + 1]}"[:300]
            return "compile_error", ln[:300]
    # A failed unittest fixture can print AssertionError before any test ran.
    for ln in lines:
        if _UNITTEST_NO_RESULT.match(ln):
            return "unattributed", f"exit {returncode} without a reliable test result: {ln}"[:300]

    # A TAP "not ok" can also mean a missing module or a failed hook. Require
    # the Node test failure and its assertion in the same diagnostic block.
    tap_case = None
    tap_test_failure = False
    deferred = False
    for idx, ln in enumerate(lines):
        if _TAP_RESULT.match(ln):
            tap_case = ln if ln.startswith("not ok ") else None
            tap_test_failure = False
            deferred = bool(_NODE_DEFERRED.search(ln))
            continue
        # An expected TODO failure may accompany a different runner error.
        if ln.startswith(("✖ ", "test at ")) or "ms) #" in ln:
            deferred = bool(_NODE_DEFERRED.search(ln))
        if deferred:
            continue
        if tap_case is not None:
            if ln == "...":
                tap_case = None
            elif _TAP_TEST_FAILURE.match(ln):
                tap_test_failure = True
            elif tap_test_failure and _TAP_ASSERTION.match(ln):
                return "fail", f"{tap_case} | {ln}"[:300]
            continue
        for pat in _FAILING_TEST_PATTERNS:
            if pat.search(ln):
                extra = ""
                if ln.startswith("--- FAIL:") and idx + 1 < len(lines):
                    nxt = lines[idx + 1]
                    if nxt != "FAIL" and not nxt.startswith("--- ") and not nxt.startswith("FAIL\t"):
                        extra = f" | {nxt}"
                elif idx > 0 and ln.startswith("FAIL") and "_test.go:" in lines[idx - 1]:
                    extra = f" | {lines[idx - 1]}"
                return "fail", f"{ln}{extra}"[:300]
    # A process failure alone says nothing about which test caught the mutation.
    summary = ""
    for ln in lines:
        if _UNATTRIBUTED_ROOT_RE.search(ln):
            summary = ln
            break
    if not summary:
        for ln in reversed(lines):
            if not _NOISE_TAIL_RE.match(ln):
                summary = ln
                break
    if not summary and lines:
        summary = lines[-1]
    tail = f": {summary}" if summary else ""
    return "unattributed", f"exit {returncode} without a recognized test failure{tail}"[:300]


def _run_cmd(cmd: str, cwd: Path, timeout: float) -> tuple[str, float, str]:
    start = time.perf_counter()
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    # Hardlink sandboxes exclude .git; disable Go VCS stamping automatically if caller did not specify it.
    goflags = env.get("GOFLAGS", "").strip()
    if "-buildvcs" not in goflags:
        env["GOFLAGS"] = f"{goflags} -buildvcs=false".strip()
    try:
        proc = subprocess.Popen(
            cmd,
            shell=True,
            cwd=str(cwd),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            errors="replace",
            start_new_session=os.name != "nt",
        )
    except OSError as exc:
        return "unattributed", time.perf_counter() - start, f"could not start command: {exc}"
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        stop_command(proc)
        return "timeout", time.perf_counter() - start, f"timed out after {timeout:.2f}s"
    elapsed = time.perf_counter() - start
    if proc.returncode == 0:
        return "pass", elapsed, ""
    status, detail = _classify_failure(out, err, proc.returncode)
    return status, elapsed, detail


def _hardlink_or_copy(src: str, dst: str) -> str:
    try:
        os.link(src, dst)
        return dst
    except OSError:
        return shutil.copy2(src, dst)


def _validate_patch_target(base: Path, rel: str, pid: str) -> tuple[Path, str]:
    """Validate patch target stays inside base and never touches excluded/dep dirs or broken symlinks."""
    rel_clean = rel.strip()
    if not rel_clean:
        raise ValueError(f"patch {pid!r}: file must be a nonempty relative path")
    raw_path = Path(rel_clean)
    if raw_path.is_absolute():
        raise ValueError(f"patch {pid!r}: file must be a relative path inside root: {rel}")
    if any(part in EXCLUDED_DIRS for part in raw_path.parts):
        raise ValueError(f"patch {pid!r}: patching inside excluded/dependency directory is not allowed: {rel}")

    joined = base / raw_path
    try:
        target_path = joined.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        if joined.is_symlink():
            raise ValueError(f"patch {pid!r}: broken or cyclic symlink: {rel}") from exc
        raise ValueError(f"patch {pid!r}: target file not found: {rel}") from exc

    if not target_path.is_file():
        raise ValueError(f"patch {pid!r}: target file not found: {rel}")
    try:
        rel_posix = target_path.relative_to(base).as_posix()
    except ValueError as exc:
        raise ValueError(f"patch {pid!r}: file resolves outside root: {rel}") from exc
    if any(part in EXCLUDED_DIRS for part in Path(rel_posix).parts):
        raise ValueError(f"patch {pid!r}: file resolves into excluded/dependency directory: {rel}")
    return target_path, rel_posix


def _rewrite_internal_symlinks(src: Path, dst: Path) -> None:
    """Rewrite absolute symlinks inside dst that targeted src so they point inside dst instead."""
    src_resolved = src.resolve()
    for dirpath, dirnames, filenames in os.walk(dst, followlinks=False):
        dp = Path(dirpath)
        for name in list(dirnames) + list(filenames):
            entry = dp / name
            if not entry.is_symlink():
                continue
            raw_target = os.readlink(entry)
            if not os.path.isabs(raw_target):
                continue
            try:
                resolved_target = Path(raw_target).resolve(strict=False)
                rel_to_src = resolved_target.relative_to(src_resolved)
            except (OSError, RuntimeError, ValueError):
                continue
            new_target = dst / rel_to_src
            entry.unlink()
            os.symlink(new_target, entry)


def _link_dependency_dirs(src: Path, dst: Path) -> None:
    """Recreate real or symlinked dependency dirs (node_modules/.venv/venv) with strict validation."""
    for dirpath, dirnames, filenames in os.walk(src, followlinks=False):
        dp = Path(dirpath)
        next_dirnames: list[str] = []
        candidates: list[str] = []
        for name in dirnames:
            if name in LINKED_DEP_DIRS:
                candidates.append(name)
            elif name in EXCLUDED_DIRS:
                continue
            else:
                next_dirnames.append(name)
        for name in filenames:
            if name in LINKED_DEP_DIRS:
                entry = dp / name
                if entry.is_symlink():
                    candidates.append(name)
        dirnames[:] = next_dirnames

        for name in candidates:
            src_entry = dp / name
            rel = src_entry.relative_to(src)
            try:
                resolved = src_entry.resolve(strict=True)
            except (OSError, RuntimeError) as exc:
                raise ValueError(f"broken or cyclic dependency link {rel.as_posix()}: {exc}") from exc
            if not resolved.is_dir():
                raise ValueError(f"dependency link {rel.as_posix()} does not point to a directory")
            dst_entry = dst / rel
            dst_entry.parent.mkdir(parents=True, exist_ok=True)
            if dst_entry.is_symlink() or dst_entry.exists():
                if dst_entry.is_dir() and not dst_entry.is_symlink():
                    shutil.rmtree(dst_entry)
                else:
                    dst_entry.unlink()
            os.symlink(resolved, dst_entry)


def _workspace_escape_hint(base: Path) -> str | None:
    nm = base / "node_modules"
    if not nm.is_dir() or nm.is_symlink():
        return None
    has_workspace_root = any(
        (parent / "pnpm-workspace.yaml").exists() or (parent / "node_modules" / ".pnpm").exists()
        for parent in base.parents
    )
    if not has_workspace_root:
        return None
    checked = 0
    scan_dirs = [nm]
    if (nm / ".bin").is_dir():
        scan_dirs.append(nm / ".bin")
    for d in scan_dirs:
        try:
            entries = sorted(d.iterdir())
        except OSError:
            continue
        for entry in entries:
            checked += 1
            if checked > 64:
                return None
            if not entry.is_symlink():
                continue
            raw_target = os.readlink(entry)
            if os.path.isabs(raw_target):
                continue
            try:
                resolved = entry.resolve(strict=False)
                resolved.relative_to(base)
            except (OSError, ValueError):
                return (
                    "node_modules contains workspace symlinks pointing outside --root; "
                    "run patches from the monorepo root with a package filter in --test-cmd"
                )
    return None


def _copy_workspace(src: Path, dst: Path) -> None:
    def _ignore(_dir: str, names: list[str]) -> set[str]:
        return {n for n in names if n in EXCLUDED_DIRS}

    shutil.copytree(src, dst, ignore=_ignore, symlinks=True, copy_function=_hardlink_or_copy)
    _rewrite_internal_symlinks(src, dst)
    _link_dependency_dirs(src, dst)


def _load_patches(source: str | os.PathLike[str]) -> list[dict]:
    if str(source) == "-":
        raw = sys.stdin.buffer.read()
    else:
        raw = Path(source).read_bytes()
    data = json.loads(raw.decode("utf-8"))
    if isinstance(data, dict) and isinstance(data.get("patches"), list):
        items = data["patches"]
    elif isinstance(data, list):
        items = data
    else:
        raise ValueError("patches JSON must be a list or an object with a 'patches' array")
    if not items:
        raise ValueError("patches list cannot be empty")
    return items


def _find_candidates(orig: str, find_s: str, limit: int = 3) -> list[dict]:
    """Return exact source lines close to find_s so callers can retry without fuzzy auto-patching."""
    target_line = ""
    for ln in find_s.splitlines():
        if ln.strip():
            target_line = ln
            break
    if not target_line:
        target_line = find_s
    t_strip = target_line.strip()
    t_norm = " ".join(target_line.split())
    candidates: list[dict] = []
    exact_norm_hits: list[tuple[int, str, str]] = []
    sub_hits: list[tuple[int, str, str]] = []
    lines = orig.splitlines()
    for lineno, raw in enumerate(lines, start=1):
        r_strip = raw.strip()
        if not r_strip:
            continue
        r_norm = " ".join(raw.split())
        if r_strip == t_strip:
            exact_norm_hits.append((lineno, raw, "leading_whitespace"))
        elif r_norm == t_norm:
            exact_norm_hits.append((lineno, raw, "whitespace"))
        elif t_norm and (t_norm in r_norm or (len(r_norm) >= 6 and r_norm in t_norm)):
            sub_hits.append((lineno, raw, "near_match"))
    for lineno, raw, diff in (exact_norm_hits + sub_hits)[:limit]:
        candidates.append({"line": lineno, "exact": raw, "difference": diff})
    return candidates


def _matched_lines(orig: str, find_s: str, limit: int = 10) -> list[int]:
    lines: list[int] = []
    start = 0
    while len(lines) < limit:
        pos = orig.find(find_s, start)
        if pos < 0:
            break
        lines.append(orig.count("\n", 0, pos) + 1)
        start = pos + len(find_s)
    return lines


def run_semantic_patches(
    root: str | os.PathLike[str],
    patches_source: str | os.PathLike[str],
    test_cmd: str = "",
    *,
    build_cmd: str | None = None,
    budget_s: float = 60.0,
    per_test_timeout_s: float | None = None,
    check_only: bool = False,
) -> dict:
    """Apply semantic fault patches one-by-one in an isolated hardlink copy (any language).

    Note: Non-patched files are hardlinked for speed, so --test-cmd/--build-cmd must not mutate
    unpatched workspace files in place. Patched files are always unlinked before writing.
    """
    started = time.perf_counter()
    try:
        base = Path(root).resolve()
        if not base.is_dir():
            raise ValueError(f"root is not a directory: {root}")
        if not math.isfinite(budget_s) or budget_s <= 0 or (
            per_test_timeout_s is not None and (not math.isfinite(per_test_timeout_s) or per_test_timeout_s <= 0)
        ):
            raise ValueError("budget_s and per_test_timeout_s must be finite and > 0")
        raw_patches = _load_patches(patches_source)
    except (OSError, ValueError, RuntimeError) as exc:
        return {"verdict": "invalid", "reason": str(exc)}

    validated: list[dict] = []
    errors: list[dict] = []
    seen_ids: set[str] = set()
    for idx, item in enumerate(raw_patches):
        if not isinstance(item, dict):
            errors.append({"index": idx, "reason": "patch_must_be_object", "message": f"patches[{idx}] must be an object"})
            continue
        pid = str(item.get("id") or f"patch-{idx + 1}").strip()
        if not pid or pid in seen_ids:
            errors.append({"id": pid, "reason": "duplicate_or_empty_id", "message": f"duplicate or empty patch id: {pid!r}"})
            continue
        seen_ids.add(pid)
        rel = item.get("file")
        find_s = item.get("find")
        rep_s = item.get("replace")
        desc = str(item.get("description") or "").strip()
        if not isinstance(rel, str) or not rel.strip():
            errors.append({"id": pid, "reason": "invalid_file", "message": f"patch {pid!r}: file must be a nonempty relative path"})
            continue
        if not isinstance(find_s, str) or not find_s:
            errors.append({"id": pid, "reason": "empty_find", "message": f"patch {pid!r}: find must be a nonempty string"})
            continue
        if not isinstance(rep_s, str) or rep_s == find_s:
            errors.append({"id": pid, "reason": "invalid_replace", "message": f"patch {pid!r}: replace must be a string different from find"})
            continue
        try:
            target_path, rel_posix = _validate_patch_target(base, rel, pid)
            orig = target_path.read_text(encoding="utf-8")
        except (OSError, ValueError, RuntimeError) as exc:
            errors.append({"id": pid, "file": rel, "reason": "invalid_target", "message": str(exc)})
            continue
        hits = orig.count(find_s)
        if hits == 0:
            errors.append({
                "id": pid,
                "file": rel_posix,
                "reason": "find_not_found",
                "message": f"patch {pid!r}: find matched 0 time(s) in {rel_posix} (expected exactly 1)",
                "candidates": _find_candidates(orig, find_s),
                "applied": False,
            })
            continue
        if hits > 1:
            errors.append({
                "id": pid,
                "file": rel_posix,
                "reason": "ambiguous_find",
                "message": f"patch {pid!r}: find matched {hits} time(s) in {rel_posix} (expected exactly 1)",
                "matched_lines": _matched_lines(orig, find_s),
                "applied": False,
            })
            continue
        validated.append({
            "id": pid,
            "file": rel_posix,
            "description": desc,
            "original": orig,
            "patched": orig.replace(find_s, rep_s, 1),
        })

    if errors:
        summary = errors[0]["message"]
        if len(errors) > 1:
            summary = f"{len(errors)} invalid patch(es); first: {summary}"
        return {"verdict": "invalid", "reason": summary, "errors": errors}

    ws_hint = _workspace_escape_hint(base)
    if check_only:
        out_chk: dict = {
            "verdict": "pass",
            "reason": f"all {len(validated)} patch(es) validated",
            "total_patches": len(validated),
            "checked_only": True,
        }
        if ws_hint:
            out_chk["warnings"] = [ws_hint]
        return out_chk
    if not test_cmd:
        return {"verdict": "invalid", "reason": "--test-cmd is required unless --check is set"}

    with tempfile.TemporaryDirectory(prefix="runtwice-patches-") as tmp:
        work = Path(tmp) / "work"
        try:
            _copy_workspace(base, work)
        except (OSError, ValueError, RuntimeError) as exc:
            return {"verdict": "invalid", "reason": str(exc)}

        base_timeout = 15.0 if per_test_timeout_s is None else per_test_timeout_s
        build_sec = 0.0
        if build_cmd:
            b_status, build_sec, b_err = _run_cmd(build_cmd, work, base_timeout)
            if b_status != "pass":
                return {
                    "verdict": "invalid",
                    "reason": f"baseline build command failed ({b_status}): {b_err}",
                    "baseline_seconds": round(build_sec, 4),
                }

        base_status, base_sec, base_err = _run_cmd(test_cmd, work, base_timeout)
        if base_status != "pass":
            hint = f"; {ws_hint}" if ws_hint else ""
            return {
                "verdict": "invalid",
                "reason": f"baseline test command failed ({base_status}): {base_err}{hint}",
                "baseline_seconds": round(build_sec + base_sec, 4),
            }

        patch_timeout = (
            min(15.0, max(2.0, (build_sec + base_sec) * 4.0))
            if per_test_timeout_s is None
            else per_test_timeout_s
        )
        killed = 0
        survived = 0
        compile_errors = 0
        unattributed = 0
        timeouts = 0
        tested = 0
        results: list[dict] = []
        budget_stopped = False

        for p in validated:
            if (time.perf_counter() - started) >= budget_s:
                budget_stopped = True
                break
            wtarget = work / p["file"]
            if wtarget.is_symlink():
                return {"verdict": "invalid", "reason": f"patch {p['id']!r}: refusing to write through symlink {p['file']}"}
            # Always unlink first so hardlinked source files in the original repo are never mutated.
            wtarget.unlink(missing_ok=True)
            wtarget.write_text(p["patched"], encoding="utf-8")
            try:
                if build_cmd:
                    b_status, b_sec, b_err = _run_cmd(build_cmd, work, patch_timeout)
                    if b_status != "pass":
                        status = "timeout" if b_status == "timeout" else "compile_error"
                        sec = b_sec
                        err = b_err
                    else:
                        status, t_sec, err = _run_cmd(test_cmd, work, patch_timeout)
                        sec = b_sec + t_sec
                else:
                    status, sec, err = _run_cmd(test_cmd, work, patch_timeout)
            finally:
                wtarget.unlink(missing_ok=True)
                wtarget.write_text(p["original"], encoding="utf-8")
            tested += 1
            if status == "fail":
                killed += 1
                outcome = "killed"
            elif status == "compile_error":
                compile_errors += 1
                outcome = "compile_error"
            elif status == "timeout":
                timeouts += 1
                outcome = "timeout"
            elif status == "pass":
                survived += 1
                outcome = "survived"
            else:
                unattributed += 1
                outcome = "unattributed"
            results.append({
                "id": p["id"],
                "file": p["file"],
                "description": p["description"],
                "outcome": outcome,
                "seconds": round(sec, 4),
                "detail": err,
            })

    elapsed = round(time.perf_counter() - started, 4)
    untested_ids = [p["id"] for p in validated[tested:]]
    counts = (
        f"killed={killed}, compile_error={compile_errors}, timeout={timeouts}, "
        f"unattributed={unattributed}, untested={len(untested_ids)}"
    )
    if survived > 0:
        verdict = "fail"
        reason = f"{survived} of {tested} attempted patch(es) survived ({counts})"
    elif killed == len(validated):
        verdict = "pass"
        reason = f"all {killed} semantic fault patch(es) killed"
    else:
        verdict = "inconclusive"
        cause = "budget expired" if budget_stopped else "incomplete evidence"
        reason = f"{cause} for {len(validated)} patch(es) ({counts})"

    return {
        "verdict": verdict,
        "reason": reason,
        "baseline_seconds": round(build_sec + base_sec, 4),
        "patch_timeout_seconds": round(patch_timeout, 4),
        "elapsed_seconds": elapsed,
        "total_patches": len(validated),
        "tested": tested,
        "killed": killed,
        "survived": survived,
        "compile_errors": compile_errors,
        "unattributed": unattributed,
        "timeout": timeouts,
        "budget_stopped": budget_stopped,
        "untested_ids": untested_ids,
        "results": results,
    }
