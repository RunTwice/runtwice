"""Isolated, zero-dependency targeted Python AST mutation testing bridge."""

from __future__ import annotations

import ast
import copy
import os
import re
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile
import time

EXCLUDED_DIRS = {
    ".git", ".hg", ".svn", ".venv", "venv", "node_modules", "__pycache__",
    ".mypy_cache", ".pytest_cache", ".ruff_cache", ".runtwice", ".temp",
    "dist", "build", "target",
}

CMP_FLIPS = {
    ast.Eq: (ast.NotEq, "==", "!="),
    ast.NotEq: (ast.Eq, "!=", "=="),
    ast.Lt: (ast.LtE, "<", "<="),
    ast.LtE: (ast.Lt, "<=", "<"),
    ast.Gt: (ast.GtE, ">", ">="),
    ast.GtE: (ast.Gt, ">=", ">"),
    ast.In: (ast.NotIn, "in", "not in"),
    ast.NotIn: (ast.In, "not in", "in"),
    ast.Is: (ast.IsNot, "is", "is not"),
    ast.IsNot: (ast.Is, "is not", "is"),
}

BOOL_FLIPS = {
    ast.And: (ast.Or, "and", "or"),
    ast.Or: (ast.And, "or", "and"),
}

BIN_FLIPS = {
    ast.Add: (ast.Sub, "+", "-"),
    ast.Sub: (ast.Add, "-", "+"),
}


def parse_lines_spec(spec: str | None) -> tuple[int, int] | None:
    if not spec:
        return None
    raw = spec.strip()
    if "-" in raw:
        parts = raw.split("-", 1)
        start, end = int(parts[0]), int(parts[1])
    else:
        start = end = int(raw)
    if start < 1 or end < start:
        raise ValueError(f"invalid line range: {spec!r}")
    return start, end


def _in_range(lineno: int | None, line_range: tuple[int, int] | None) -> bool:
    if lineno is None:
        return False
    if line_range is None:
        return True
    return line_range[0] <= lineno <= line_range[1]


def _is_docstring_expr(parent: ast.AST | None, node: ast.AST) -> bool:
    if not isinstance(parent, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return False
    return bool(parent.body and parent.body[0] is node and isinstance(node, ast.Expr))


def enumerate_mutants(source: str, line_range: tuple[int, int] | None = None) -> list[dict]:
    """Return candidate single-site AST mutations as dicts with patched source."""
    tree = ast.parse(source)
    source_lines = source.splitlines()
    candidates: list[dict] = []

    # Collect (node_index, kind, apply_fn_desc) by walking in deterministic order
    nodes: list[ast.AST] = []
    skip_nodes: set[int] = set()

    def _mark_skip(parent: ast.AST) -> None:
        for child in ast.iter_child_nodes(parent):
            if _is_docstring_expr(parent, child):
                for sub in ast.walk(child):
                    skip_nodes.add(id(sub))
            else:
                _mark_skip(child)

    _mark_skip(tree)
    for node in ast.walk(tree):
        nodes.append(node)

    def _line_text(lineno: int) -> str:
        if 1 <= lineno <= len(source_lines):
            return source_lines[lineno - 1].strip()
        return ""

    for idx, node in enumerate(nodes):
        if id(node) in skip_nodes:
            continue
        lineno = getattr(node, "lineno", None)
        if not _in_range(lineno, line_range):
            continue

        mutations: list[tuple[str, str, str, object]] = []
        if isinstance(node, ast.Compare):
            for op_i, op in enumerate(node.ops):
                flip = CMP_FLIPS.get(type(op))
                if flip:
                    cls, old_s, new_s = flip
                    mutations.append(("compare", old_s, new_s, ("cmp", op_i, cls)))
        elif isinstance(node, ast.BoolOp):
            flip = BOOL_FLIPS.get(type(node.op))
            if flip:
                cls, old_s, new_s = flip
                mutations.append(("boolop", old_s, new_s, ("boolop", cls)))
        elif isinstance(node, ast.BinOp):
            flip = BIN_FLIPS.get(type(node.op))
            if flip:
                cls, old_s, new_s = flip
                mutations.append(("binop", old_s, new_s, ("binop", cls)))
        elif isinstance(node, ast.Constant):
            if type(node.value) is bool:
                mutations.append(("bool_const", repr(node.value), repr(not node.value), ("const", not node.value)))
            elif type(node.value) is int and node.value in (0, 1):
                new_val = node.value + 1
                mutations.append(("int_boundary", repr(node.value), repr(new_val), ("const", new_val)))

        for kind, old_s, new_s, spec in mutations:
            cloned = copy.deepcopy(tree)
            target_node = list(ast.walk(cloned))[idx]
            mode = spec[0]
            if mode == "cmp":
                _, op_i, cls = spec
                target_node.ops[op_i] = cls()
            elif mode == "boolop":
                _, cls = spec
                target_node.op = cls()
            elif mode == "binop":
                _, cls = spec
                target_node.op = cls()
            elif mode == "const":
                _, val = spec
                target_node.value = val
            ast.fix_missing_locations(cloned)
            patched = ast.unparse(cloned) + "\n"
            if patched == source:
                continue
            candidates.append({
                "id": len(candidates) + 1,
                "line": lineno,
                "kind": kind,
                "change": f"{old_s} -> {new_s}",
                "before": _line_text(lineno),
                "after": ast.unparse(target_node),
                "patched_source": patched,
            })

    return candidates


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
    re.compile(r"^--- FAIL:\s+(\S+.*)"),
    re.compile(r"^FAILED\s+(\S+.*)"),
    re.compile(r"^(?:FAIL|ERROR):\s+(\S+\s*\(.+\))"),
    re.compile(r"^test\s+(\S+)\s+\.\.\.\s+FAILED"),
    re.compile(r"^[×✕]\s+(.+)"),
)


def _classify_failure(out: str, err: str, returncode: int) -> tuple[str, str]:
    """Distinguish compile/build/syntax errors from real test failures to prevent false kills."""
    combined = "\n".join(part for part in (out, err) if part)
    lines = [ln.strip() for ln in combined.splitlines() if ln.strip()]
    for idx, ln in enumerate(lines):
        if any(pat.search(ln) for pat in _COMPILE_ERROR_PATTERNS):
            # Preserve the preceding root-cause line for trailing hints like `[build failed]` or `Use -buildvcs=false`.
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
    for idx, ln in enumerate(lines):
        for pat in _FAILING_TEST_PATTERNS:
            if pat.search(ln):
                # Append short assertion context line if Go/pytest prints it right next to FAIL.
                extra = ""
                if ln.startswith("--- FAIL:") and idx + 1 < len(lines):
                    nxt = lines[idx + 1]
                    if nxt != "FAIL" and not nxt.startswith("--- ") and not nxt.startswith("FAIL\t"):
                        extra = f" | {nxt}"
                elif idx > 0 and ln.startswith("FAIL") and "_test.go:" in lines[idx - 1]:
                    extra = f" | {lines[idx - 1]}"
                return "fail", f"{ln}{extra}"[:300]
    tail = lines[-1][:300] if lines else f"exit {returncode}"
    return "fail", tail


def _run_cmd(cmd: str, cwd: Path, timeout: float) -> tuple[str, float, str]:
    start = time.perf_counter()
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    # Hardlink sandboxes exclude .git; disable Go VCS stamping automatically if caller did not specify it.
    goflags = env.get("GOFLAGS", "").strip()
    if "-buildvcs" not in goflags:
        env["GOFLAGS"] = f"{goflags} -buildvcs=false".strip()
    proc = subprocess.Popen(
        cmd,
        shell=True,
        cwd=str(cwd),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.communicate()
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


def _copy_workspace(src: Path, dst: Path) -> None:
    def _ignore(_dir: str, names: list[str]) -> set[str]:
        return {n for n in names if n in EXCLUDED_DIRS}

    shutil.copytree(src, dst, ignore=_ignore, symlinks=True, copy_function=_hardlink_or_copy)


def run_targeted_mutation(
    root: str | os.PathLike,
    target_rel: str,
    test_cmd: str,
    *,
    lines_spec: str | None = None,
    max_mutants: int = 25,
    budget_s: float = 30.0,
    per_test_timeout_s: float = 10.0,
) -> dict:
    """Run targeted AST mutations on an isolated temporary copy of root."""
    started = time.perf_counter()
    try:
        base = Path(root).resolve()
        if not base.is_dir():
            raise ValueError(f"root is not a directory: {root}")
        target_path = (base / target_rel).resolve()
        if not target_path.is_file():
            raise ValueError(f"target file not found: {target_rel}")
        try:
            rel_posix = target_path.relative_to(base).as_posix()
        except ValueError as exc:
            raise ValueError("target must be inside root directory") from exc
        if max_mutants < 1 or budget_s <= 0 or per_test_timeout_s <= 0:
            raise ValueError("max_mutants must be >= 1 and budgets/timeouts must be > 0")
        line_range = parse_lines_spec(lines_spec)
        original_source = target_path.read_text(encoding="utf-8")
        candidates = enumerate_mutants(original_source, line_range=line_range)
    except (OSError, SyntaxError, ValueError) as exc:
        return {"verdict": "invalid", "reason": str(exc)}

    if not candidates:
        return {
            "verdict": "inconclusive",
            "reason": "no candidate mutations found in target scope",
            "target": rel_posix,
            "lines": lines_spec,
            "candidates": 0,
            "tested": 0,
            "killed": 0,
            "survived": 0,
            "timeout": 0,
            "survived_mutants": [],
        }

    with tempfile.TemporaryDirectory(prefix="runtwice-mutate-") as tmp:
        work = Path(tmp) / "work"
        _copy_workspace(base, work)
        work_target = work / rel_posix

        base_status, base_sec, base_err = _run_cmd(test_cmd, work, per_test_timeout_s)
        if base_status != "pass":
            return {
                "verdict": "invalid",
                "reason": f"baseline test command failed ({base_status}): {base_err}",
                "target": rel_posix,
                "baseline_seconds": round(base_sec, 4),
            }

        mutant_timeout = min(per_test_timeout_s, max(1.5, base_sec * 4.0))
        selected = candidates[:max_mutants]
        killed = 0
        survived = 0
        timeouts = 0
        tested = 0
        survived_list: list[dict] = []
        budget_stopped = False

        for cand in selected:
            if (time.perf_counter() - started) >= budget_s:
                budget_stopped = True
                break
            # Always unlink first so hardlinked source files in the original repo are never mutated!
            work_target.unlink(missing_ok=True)
            work_target.write_text(cand["patched_source"], encoding="utf-8")
            try:
                status, _, _ = _run_cmd(test_cmd, work, mutant_timeout)
            finally:
                work_target.unlink(missing_ok=True)
                work_target.write_text(original_source, encoding="utf-8")
            tested += 1
            if status == "fail":
                killed += 1
            elif status == "timeout":
                timeouts += 1
            else:
                survived += 1
                if len(survived_list) < 5:
                    survived_list.append({
                        "id": cand["id"],
                        "line": cand["line"],
                        "kind": cand["kind"],
                        "change": cand["change"],
                        "before": cand["before"],
                        "after": cand["after"],
                    })

    elapsed = round(time.perf_counter() - started, 4)
    if tested == 0:
        verdict = "inconclusive"
        reason = "budget expired before testing any mutant"
    elif survived > 0:
        verdict = "fail"
        reason = f"{survived} of {tested} tested mutants survived (killed={killed}, timeout={timeouts})"
    elif killed > 0:
        verdict = "pass"
        reason = f"all {killed} non-timeout mutants killed (tested={tested}, timeout={timeouts})"
    else:
        verdict = "inconclusive"
        reason = f"no mutants cleanly killed (tested={tested}, timeout={timeouts})"

    return {
        "verdict": verdict,
        "reason": reason,
        "target": rel_posix,
        "lines": lines_spec,
        "baseline_seconds": round(base_sec, 4),
        "elapsed_seconds": elapsed,
        "candidates": len(candidates),
        "tested": tested,
        "killed": killed,
        "survived": survived,
        "timeout": timeouts,
        "budget_stopped": budget_stopped,
        "survived_mutants": survived_list,
    }


def _load_patches(source: str | os.PathLike) -> list[dict]:
    import json
    import sys as _sys

    if str(source) == "-":
        raw = _sys.stdin.buffer.read()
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


def run_semantic_patches(
    root: str | os.PathLike,
    patches_source: str | os.PathLike,
    test_cmd: str,
    *,
    build_cmd: str | None = None,
    budget_s: float = 60.0,
    per_test_timeout_s: float = 15.0,
) -> dict:
    """Apply LLM-authored semantic fault patches one-by-one in an isolated hardlink copy (any language)."""
    started = time.perf_counter()
    try:
        base = Path(root).resolve()
        if not base.is_dir():
            raise ValueError(f"root is not a directory: {root}")
        if budget_s <= 0 or per_test_timeout_s <= 0:
            raise ValueError("budget_s and per_test_timeout_s must be > 0")
        raw_patches = _load_patches(patches_source)
        validated: list[dict] = []
        seen_ids: set[str] = set()
        for idx, item in enumerate(raw_patches):
            if not isinstance(item, dict):
                raise ValueError(f"patches[{idx}] must be an object")
            pid = str(item.get("id") or f"patch-{idx + 1}").strip()
            if not pid or pid in seen_ids:
                raise ValueError(f"duplicate or empty patch id: {pid!r}")
            seen_ids.add(pid)
            rel = item.get("file")
            find_s = item.get("find")
            rep_s = item.get("replace")
            desc = str(item.get("description") or "").strip()
            if not isinstance(rel, str) or not rel.strip():
                raise ValueError(f"patch {pid!r}: file must be a nonempty relative path")
            if not isinstance(find_s, str) or not find_s:
                raise ValueError(f"patch {pid!r}: find must be a nonempty string")
            if not isinstance(rep_s, str) or rep_s == find_s:
                raise ValueError(f"patch {pid!r}: replace must be a string different from find")
            target_path = (base / rel).resolve()
            if not target_path.is_file():
                raise ValueError(f"patch {pid!r}: target file not found: {rel}")
            try:
                rel_posix = target_path.relative_to(base).as_posix()
            except ValueError as exc:
                raise ValueError(f"patch {pid!r}: file must be inside root") from exc
            orig = target_path.read_text(encoding="utf-8")
            hits = orig.count(find_s)
            if hits != 1:
                raise ValueError(f"patch {pid!r}: find matched {hits} time(s) in {rel_posix} (expected exactly 1)")
            validated.append({
                "id": pid,
                "file": rel_posix,
                "description": desc,
                "original": orig,
                "patched": orig.replace(find_s, rep_s, 1),
            })
    except (OSError, ValueError) as exc:
        return {"verdict": "invalid", "reason": str(exc)}

    with tempfile.TemporaryDirectory(prefix="runtwice-patches-") as tmp:
        work = Path(tmp) / "work"
        _copy_workspace(base, work)

        build_sec = 0.0
        if build_cmd:
            b_status, build_sec, b_err = _run_cmd(build_cmd, work, per_test_timeout_s)
            if b_status != "pass":
                return {
                    "verdict": "invalid",
                    "reason": f"baseline build command failed ({b_status}): {b_err}",
                    "baseline_seconds": round(build_sec, 4),
                }

        base_status, base_sec, base_err = _run_cmd(test_cmd, work, per_test_timeout_s)
        if base_status != "pass":
            return {
                "verdict": "invalid",
                "reason": f"baseline test command failed ({base_status}): {base_err}",
                "baseline_seconds": round(build_sec + base_sec, 4),
            }

        patch_timeout = min(per_test_timeout_s, max(2.0, (build_sec + base_sec) * 4.0))
        killed = 0
        survived = 0
        compile_errors = 0
        timeouts = 0
        tested = 0
        results: list[dict] = []
        budget_stopped = False

        for p in validated:
            if (time.perf_counter() - started) >= budget_s:
                budget_stopped = True
                break
            wtarget = work / p["file"]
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
            else:
                survived += 1
                outcome = "survived"
            results.append({
                "id": p["id"],
                "file": p["file"],
                "description": p["description"],
                "outcome": outcome,
                "seconds": round(sec, 4),
                "detail": err,
            })

    elapsed = round(time.perf_counter() - started, 4)
    if tested == 0:
        verdict = "inconclusive"
        reason = "budget expired before testing any patch"
    elif survived > 0:
        verdict = "fail"
        reason = (
            f"{survived} of {tested} semantic fault patch(es) survived "
            f"(killed={killed}, compile_error={compile_errors}, timeout={timeouts})"
        )
    elif compile_errors > 0:
        verdict = "inconclusive"
        reason = (
            f"{compile_errors} of {tested} semantic fault patch(es) failed to compile "
            f"(killed={killed}, timeout={timeouts}); fix non-compiling patches and re-run"
        )
    elif killed > 0:
        verdict = "pass"
        reason = f"all {killed} non-timeout semantic fault patch(es) killed (tested={tested}, timeout={timeouts})"
    else:
        verdict = "inconclusive"
        reason = f"no semantic fault cleanly killed (tested={tested}, timeout={timeouts})"

    return {
        "verdict": verdict,
        "reason": reason,
        "baseline_seconds": round(build_sec + base_sec, 4),
        "elapsed_seconds": elapsed,
        "total_patches": len(validated),
        "tested": tested,
        "killed": killed,
        "survived": survived,
        "compile_errors": compile_errors,
        "timeout": timeouts,
        "budget_stopped": budget_stopped,
        "results": results,
    }
