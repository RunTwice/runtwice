"""Noise-slicing execution bridges for external verification engines."""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def _strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def _run_process(
    argv: list[str],
    cwd: Path,
    timeout: float,
    env: dict[str, str] | None = None,
) -> tuple[int | None, str, str, float, bool]:
    start = time.perf_counter()
    proc = subprocess.Popen(
        argv,
        cwd=str(cwd),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    try:
        out, err = proc.communicate(timeout=timeout)
        return proc.returncode, out, err, time.perf_counter() - start, False
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        out, err = proc.communicate()
        return None, out or "", err or "", time.perf_counter() - start, True


def run_go_fuzz(
    cwd: str | os.PathLike,
    target: str,
    *,
    package: str = ".",
    budget_s: int = 10,
    timeout_s: float | None = None,
) -> dict:
    """Run Go native fuzzing with noise stripping and corpus extraction."""
    go_bin = shutil.which("go")
    if not go_bin:
        return {"verdict": "invalid", "reason": "go executable not found on PATH"}
    if budget_s < 1:
        return {"verdict": "invalid", "reason": "budget_s must be >= 1"}
    if not target or not re.match(r"^[A-Za-z0-9_]+$", target):
        return {"verdict": "invalid", "reason": f"invalid Go fuzz target name: {target!r}"}

    work = Path(cwd).resolve()
    if not work.is_dir():
        return {"verdict": "invalid", "reason": f"directory not found: {cwd}"}

    pkg_dir = (work / package).resolve() if package.startswith(".") else work
    corpus_dir = pkg_dir / "testdata" / "fuzz" / target
    before_entries = set(p.name for p in corpus_dir.iterdir() if p.is_file()) if corpus_dir.is_dir() else set()

    hard_timeout = timeout_s if timeout_s is not None else float(budget_s) + 30.0
    argv = [go_bin, "test", package, "-run=^$", f"-fuzz=^{target}$", f"-fuzztime={budget_s}s"]
    rc, raw_out, raw_err, elapsed, timed_out = _run_process(argv, work, timeout=hard_timeout)
    combined = _strip_ansi((raw_out or "") + ("\n" + raw_err if raw_err else ""))
    lines = [l.rstrip() for l in combined.splitlines()]

    if timed_out:
        return {
            "verdict": "invalid",
            "reason": f"go test -fuzz exceeded hard timeout ({hard_timeout:.1f}s)",
            "elapsed_seconds": round(elapsed, 4),
            "command": " ".join(argv),
        }

    # Parse execution stats
    execs = 0
    new_interesting = 0
    for line in lines:
        m = re.search(r"execs:\s*(\d+)", line)
        if m:
            execs = max(execs, int(m.group(1)))
        mi = re.search(r"new interesting:\s*(\d+)", line)
        if mi:
            new_interesting = max(new_interesting, int(mi.group(1)))

    # Parse failing corpus path & replay command
    failing_rel: str | None = None
    replay_cmd: str | None = None
    for idx, line in enumerate(lines):
        mf = re.search(r"Failing input written to\s+(\S+)", line)
        if mf:
            failing_rel = mf.group(1)
        if line.strip() == "To re-run:" and idx + 1 < len(lines):
            replay_cmd = lines[idx + 1].strip()

    # Fallback check for newly created corpus file
    if failing_rel is None and corpus_dir.is_dir():
        after_entries = set(p.name for p in corpus_dir.iterdir() if p.is_file())
        added = sorted(after_entries - before_entries)
        if added:
            failing_rel = str((corpus_dir / added[0]).relative_to(work))
            if replay_cmd is None:
                replay_cmd = f"go test {package} -run=^{target}/{added[0]}$"

    corpus_preview: str | None = None
    if failing_rel:
        cpath = (pkg_dir / failing_rel) if not (work / failing_rel).is_file() else (work / failing_rel)
        if cpath.is_file():
            corpus_preview = cpath.read_text(encoding="utf-8", errors="replace")[:1024].strip()

    # Slice noise: drop routine "fuzz: elapsed:" lines
    filtered = [l for l in lines if l.strip() and not l.strip().startswith("fuzz: elapsed:")]

    if any("testing: warning: no tests to run" in l or "no fuzz tests to run" in l for l in lines):
        return {
            "verdict": "inconclusive",
            "reason": f"no fuzz target matched ^{target}$ in package {package}",
            "target": target,
            "package": package,
            "executions": execs,
            "elapsed_seconds": round(elapsed, 4),
        }

    if rc == 0:
        # Check that baseline coverage or fuzzing actually ran
        ran_fuzz = execs > 0 or any("gathering baseline coverage" in l for l in lines)
        if not ran_fuzz:
            return {
                "verdict": "inconclusive",
                "reason": "go test exited 0 without fuzzing any inputs",
                "target": target,
                "package": package,
                "executions": 0,
                "elapsed_seconds": round(elapsed, 4),
            }
        return {
            "verdict": "no_violation_found",
            "reason": f"completed {budget_s}s fuzz budget with no failure (executions={execs})",
            "target": target,
            "package": package,
            "budget_seconds": budget_s,
            "executions": execs,
            "new_interesting": new_interesting,
            "elapsed_seconds": round(elapsed, 4),
        }

    # Distinguish build/setup errors vs real fuzz failure
    if failing_rel is None and any(
        k in combined for k in ("[build failed]", "[setup failed]", "cannot find package", "no Go files")
    ):
        return {
            "verdict": "invalid",
            "reason": "go test failed to build or set up fuzz target",
            "target": target,
            "package": package,
            "elapsed_seconds": round(elapsed, 4),
            "excerpt": "\n".join(filtered[-12:]),
        }

    # Extract concise failure message lines
    fail_lines = [l for l in filtered if "FAIL:" in l or ".go:" in l or "panic:" in l][:10]
    return {
        "verdict": "fail",
        "reason": fail_lines[-1].strip() if fail_lines else f"fuzz target {target} failed",
        "target": target,
        "package": package,
        "executions": execs,
        "new_interesting": new_interesting,
        "elapsed_seconds": round(elapsed, 4),
        "corpus_file": failing_rel,
        "failing_input": corpus_preview,
        "replay_command": replay_cmd,
        "excerpt": "\n".join(filtered[-15:]),
    }


_HYPOTHESIS_RUNNER_SNIPPET = r'''
import json, os, runpy, sys, unittest

marker_path = os.environ["RUNTWICE_HYP_MARKER"]
target = os.environ["RUNTWICE_HYP_TARGET"]
mode = os.environ["RUNTWICE_HYP_MODE"]

count = {"examples": 0, "given_calls": 0}

try:
    import hypothesis
    from hypothesis import core as _hcore
except Exception as exc:
    with open(marker_path, "w", encoding="utf-8") as fh:
        json.dump({"import_error": str(exc)}, fh)
    raise SystemExit(3)

_orig_given = hypothesis.given

def _wrapped_given(*g_args, **g_kwargs):
    dec = _orig_given(*g_args, **g_kwargs)
    def _wrap(fn):
        def _counted(*a, **kw):
            count["examples"] += 1
            return fn(*a, **kw)
        _counted.__name__ = getattr(fn, "__name__", "prop")
        _counted.__qualname__ = getattr(fn, "__qualname__", _counted.__name__)
        _counted.__module__ = getattr(fn, "__module__", "__main__")
        wrapped = dec(_counted)
        def _outer(*oa, **okw):
            count["given_calls"] += 1
            return wrapped(*oa, **okw)
        _outer.__name__ = _counted.__name__
        _outer.__qualname__ = _counted.__qualname__
        _outer.__module__ = _counted.__module__
        if hasattr(wrapped, "is_hypothesis_test"):
            _outer.is_hypothesis_test = wrapped.is_hypothesis_test
        if hasattr(wrapped, "hypothesis"):
            _outer.hypothesis = wrapped.hypothesis
        return _outer
    return _wrap

hypothesis.given = _wrapped_given
_hcore.given = _wrapped_given

exit_code = 0
try:
    if mode == "unittest":
        loader = unittest.TestLoader()
        if os.path.isfile(target):
            d = os.path.dirname(os.path.abspath(target))
            if d not in sys.path:
                sys.path.insert(0, d)
            suite = loader.discover(start_dir=d, pattern=os.path.basename(target))
        else:
            suite = loader.loadTestsFromName(target)
        res = unittest.TextTestRunner(verbosity=2).run(suite)
        exit_code = 0 if res.wasSuccessful() else 1
    else:
        runpy.run_path(target, run_name="__main__")
except SystemExit as exc:
    exit_code = exc.code if isinstance(exc.code, int) else 1
except BaseException:
    import traceback
    traceback.print_exc()
    exit_code = 1
finally:
    with open(marker_path, "w", encoding="utf-8") as fh:
        json.dump(count, fh)

raise SystemExit(exit_code)
'''


def slice_hypothesis_output(text: str) -> dict:
    """Extract Falsifying example block and concise error summary from Hypothesis output."""
    clean = _strip_ansi(text)
    lines = clean.splitlines()
    falsifying: list[str] = []
    capturing = False
    for line in lines:
        if "Falsifying example:" in line:
            capturing = True
            falsifying.append(line.strip())
            continue
        if capturing:
            if not line.strip() or line.startswith(("===", "---", "Traceback ", "You can reproduce", "Ran ")):
                capturing = False
            else:
                falsifying.append(line.rstrip())

    reproduce = next((l.strip() for l in lines if "@reproduce_failure" in l), None)
    err_line = next(
        (l.strip() for l in reversed(lines) if re.match(r"^[A-Za-z_][A-Za-z0-9_.]*(?:Error|Exception):", l.strip())),
        None,
    )
    return {
        "falsifying_example": "\n".join(falsifying) if falsifying else None,
        "reproduce_decorator": reproduce,
        "error_summary": err_line,
    }


def run_hypothesis(
    cwd: str | os.PathLike,
    target: str,
    *,
    mode: str = "auto",
    budget_s: float = 30.0,
    python_bin: str | None = None,
    use_uv: bool = False,
) -> dict:
    """Run a Python Hypothesis script or unittest file with counterexample slicing."""
    if budget_s <= 0:
        return {"verdict": "invalid", "reason": "budget_s must be > 0"}
    work = Path(cwd).resolve()
    if not work.is_dir():
        return {"verdict": "invalid", "reason": f"directory not found: {cwd}"}

    target_path = (work / target).resolve() if not Path(target).is_absolute() else Path(target)
    if mode == "auto":
        if target_path.is_file() and target_path.name.startswith("test_"):
            resolved_mode = "unittest"
        elif target_path.is_file():
            resolved_mode = "script"
        else:
            resolved_mode = "unittest"
    elif mode in ("script", "unittest"):
        resolved_mode = mode
    else:
        return {"verdict": "invalid", "reason": f"invalid mode {mode!r}; expected auto, script, or unittest"}

    if resolved_mode == "script" and not target_path.is_file():
        return {"verdict": "invalid", "reason": f"script not found: {target}"}

    py = python_bin or sys.executable
    if use_uv:
        uv_bin = shutil.which("uv")
        if not uv_bin:
            return {"verdict": "invalid", "reason": "--uv requested but uv is not installed"}
        argv = [uv_bin, "run", "--with", "hypothesis", "python3", "-B", "-c", _HYPOTHESIS_RUNNER_SNIPPET]
    else:
        argv = [py, "-B", "-c", _HYPOTHESIS_RUNNER_SNIPPET]

    with tempfile.TemporaryDirectory(prefix="runtwice-hyp-") as tmp:
        marker = Path(tmp) / "marker.json"
        env = dict(os.environ)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["RUNTWICE_HYP_MARKER"] = str(marker)
        env["RUNTWICE_HYP_TARGET"] = str(target_path) if target_path.is_file() else target
        env["RUNTWICE_HYP_MODE"] = resolved_mode
        existing_pp = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = f"{work}{os.pathsep}{existing_pp}" if existing_pp else str(work)

        rc, raw_out, raw_err, elapsed, timed_out = _run_process(argv, work, timeout=budget_s, env=env)
        meta = json.loads(marker.read_text(encoding="utf-8")) if marker.is_file() else {}

    combined = _strip_ansi((raw_out or "") + ("\n" + raw_err if raw_err else ""))
    if timed_out:
        return {
            "verdict": "invalid",
            "reason": f"hypothesis run exceeded budget ({budget_s}s)",
            "elapsed_seconds": round(elapsed, 4),
        }

    if "import_error" in meta:
        return {
            "verdict": "invalid",
            "reason": f"hypothesis not importable: {meta['import_error']}",
            "install_hint": "pip install hypothesis  # or pass --python /path/to/venv/bin/python or --uv",
            "elapsed_seconds": round(elapsed, 4),
        }

    examples = int(meta.get("examples", 0))
    given_calls = int(meta.get("given_calls", 0))
    sliced = slice_hypothesis_output(combined)

    if rc == 0:
        if examples == 0:
            return {
                "verdict": "inconclusive",
                "reason": "process exited 0 but zero @given Hypothesis examples executed",
                "target": target,
                "mode": resolved_mode,
                "examples_run": 0,
                "given_calls": given_calls,
                "elapsed_seconds": round(elapsed, 4),
            }
        return {
            "verdict": "no_violation_found",
            "reason": f"ran {examples} Hypothesis examples across {given_calls} @given call(s) with no failure",
            "target": target,
            "mode": resolved_mode,
            "examples_run": examples,
            "given_calls": given_calls,
            "elapsed_seconds": round(elapsed, 4),
        }

    if sliced["falsifying_example"]:
        reason = sliced["error_summary"] or "Hypothesis found a falsifying example"
        verdict = "fail"
    elif examples > 0:
        reason = sliced["error_summary"] or f"property failed after {examples} examples"
        verdict = "fail"
    else:
        reason = sliced["error_summary"] or f"target failed before executing Hypothesis examples (exit {rc})"
        verdict = "invalid"

    tail_lines = [l for l in combined.splitlines() if l.strip()][-15:]
    return {
        "verdict": verdict,
        "reason": reason,
        "target": target,
        "mode": resolved_mode,
        "examples_run": examples,
        "given_calls": given_calls,
        "elapsed_seconds": round(elapsed, 4),
        "falsifying_example": sliced["falsifying_example"],
        "reproduce_decorator": sliced["reproduce_decorator"],
        "error_summary": sliced["error_summary"],
        "excerpt": "\n".join(tail_lines),
    }
