"""Structured test-execution parsers and anti-empty-run checks for `runtwice patches`."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

_UNITTEST_ZERO_RE = re.compile(r"(?m)^Ran\s+0\s+tests?\b")
_PYTEST_ZERO_RE = re.compile(r"(?i)(?:\bno tests ran\b|\bcollected 0 items\b)")
_JS_NO_FILES_RE = re.compile(r"(?i)\bNo test files found\b")
_CARGO_RESULT_RE = re.compile(r"test result:\s+(?:ok|FAILED)\.\s+(\d+)\s+passed;\s+(\d+)\s+failed;")
_GO_NO_TESTS_RE = re.compile(r"\[(?:no test files|no tests to run)\]")
_GO_PASS_LINE_RE = re.compile(r"(?m)^--- PASS:")
_GO_OK_PKG_RE = re.compile(r"(?m)^ok\s+\S+.*")
_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def _is_nonneg_int(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool) and val >= 0


def _unobserved(source: str = "none") -> dict[str, Any]:
    return {
        "source": source,
        "status": "unobserved",
        "executed": None,
        "passed": None,
        "failed": None,
        "skipped": None,
        "unknown": None,
    }


def _unparsed(source: str, detail: str) -> dict[str, Any]:
    return {
        "source": source,
        "status": "unparsed",
        "executed": None,
        "passed": None,
        "failed": None,
        "skipped": None,
        "unknown": None,
        "error": detail[:240],
    }


def parse_go_json(stdout: str) -> tuple[dict[str, Any], str]:
    """Parse `go test -json` stdout. Counts only test-level terminal events, never package passes."""
    states: dict[tuple[str, str], str] = {}
    decoded_output: list[str] = []
    parsed_events = 0
    for raw in stdout.splitlines():
        line = raw.strip()
        if not line or not line.startswith("{"):
            continue
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if not isinstance(ev, dict):
            continue
        parsed_events += 1
        if ev.get("Action") == "output" and isinstance(ev.get("Output"), str):
            decoded_output.append(ev["Output"])
        test = ev.get("Test")
        action = ev.get("Action")
        if isinstance(test, str) and test and action in ("pass", "fail", "skip"):
            pkg = ev.get("Package") if isinstance(ev.get("Package"), str) else ""
            states[(pkg, test)] = action
    if parsed_events == 0:
        return _unparsed("go-json", "no JSON test events found in stdout"), stdout

    passed = sum(1 for v in states.values() if v == "pass")
    failed = sum(1 for v in states.values() if v == "fail")
    skipped = sum(1 for v in states.values() if v == "skip")
    executed_tests = [
        f"{pkg}::{test}" if pkg else test
        for (pkg, test), status in states.items()
        if status in ("pass", "fail")
    ]
    failed_tests = [
        f"{pkg}::{test}" if pkg else test
        for (pkg, test), status in states.items()
        if status == "fail"
    ]
    info = {
        "source": "go-json",
        "status": "observed",
        "executed": passed + failed,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "unknown": 0,
        "executed_tests": executed_tests,
        "failed_tests": failed_tests,
    }
    return info, "".join(decoded_output) if decoded_output else stdout


def _extract_json_object(stdout: str) -> dict[str, Any] | None:
    stripped = stdout.strip()
    if stripped.startswith("{"):
        try:
            obj = json.loads(stripped)
            return obj if isinstance(obj, dict) else None
        except ValueError:
            pass
    # Fall back to scanning candidate `{...}` spans when a runner prints preamble/footer text.
    decoder = json.JSONDecoder()
    idx = stdout.find("{")
    while idx >= 0:
        try:
            obj, _end = decoder.raw_decode(stdout, idx)
            if isinstance(obj, dict) and "testResults" in obj:
                return obj
        except ValueError:
            pass
        idx = stdout.find("{", idx + 1)
    return None


def parse_vitest_json(stdout: str) -> dict[str, Any]:
    """Parse Vitest JSON reporter output from assertionResults[].status."""
    data = _extract_json_object(stdout)
    if data is None or not isinstance(data.get("testResults"), list):
        return _unparsed("vitest-json", "no valid Vitest JSON report (with testResults[]) found in stdout")

    passed = 0
    failed = 0
    skipped = 0
    unknown = 0
    executed_tests: list[str] = []
    failed_tests: list[str] = []
    for suite in data["testResults"]:
        if not isinstance(suite, dict):
            continue
        suite_name = str(suite.get("name") or "")
        assertions = suite.get("assertionResults")
        if not isinstance(assertions, list):
            continue
        for item in assertions:
            if not isinstance(item, dict):
                unknown += 1
                continue
            status = item.get("status")
            full_name = str(item.get("fullName") or item.get("title") or suite_name)
            if status == "passed":
                passed += 1
                executed_tests.append(full_name)
            elif status == "failed":
                failed += 1
                executed_tests.append(full_name)
                failed_tests.append(full_name)
            elif status in ("skipped", "pending", "todo", "disabled"):
                skipped += 1
            else:
                unknown += 1
    return {
        "source": "vitest-json",
        "status": "observed",
        "executed": passed + failed,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "unknown": unknown,
        "executed_tests": executed_tests,
        "failed_tests": failed_tests,
    }


def _reject_dup_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"duplicate key {k!r}")
        out[k] = v
    return out


def parse_summary_file(path: Path) -> dict[str, Any]:
    """Strictly parse a standardized schema_version=1 execution summary JSON file."""
    if not path.is_file():
        return _unparsed("summary", f"summary file not written: {path.name}")
    try:
        raw = path.read_text(encoding="utf-8")
        data = json.loads(raw, object_pairs_hook=_reject_dup_keys)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        return _unparsed("summary", f"invalid summary JSON: {exc}")
    if not isinstance(data, dict):
        return _unparsed("summary", "summary JSON must be an object")
    if data.get("schema_version") != 1 or isinstance(data.get("schema_version"), bool):
        return _unparsed("summary", "summary schema_version must be integer 1")
    for field in ("executed", "passed", "failed", "skipped"):
        if not _is_nonneg_int(data.get(field)):
            return _unparsed("summary", f"summary {field!r} must be a non-negative integer")
    unknown = data.get("unknown", 0)
    if not _is_nonneg_int(unknown):
        return _unparsed("summary", "summary 'unknown' must be a non-negative integer")
    tests_val = data.get("tests")
    executed_tests: list[str] | None = None
    if tests_val is not None:
        if not isinstance(tests_val, list) or not all(isinstance(t, str) for t in tests_val):
            return _unparsed("summary", "summary 'tests' must be a list of strings")
        executed_tests = list(tests_val)
    failed_val = data.get("failed_tests")
    failed_tests: list[str] = []
    if isinstance(failed_val, list) and all(isinstance(t, str) for t in failed_val):
        failed_tests = list(failed_val)
    info: dict[str, Any] = {
        "source": "summary",
        "status": "observed",
        "executed": data["executed"],
        "passed": data["passed"],
        "failed": data["failed"],
        "skipped": data["skipped"],
        "unknown": unknown,
    }
    if executed_tests is not None:
        info["executed_tests"] = executed_tests
    if failed_tests:
        info["failed_tests"] = failed_tests
    return info


def detect_zero_tests(stdout: str, stderr: str) -> dict[str, Any] | None:
    """Detect unambiguous zero-test output on exit-0 runs without fragile framework regex spam."""
    combined = _ANSI_RE.sub("", "\n".join(part for part in (stdout, stderr) if part))
    if (
        _UNITTEST_ZERO_RE.search(combined)
        or _PYTEST_ZERO_RE.search(combined)
        or _JS_NO_FILES_RE.search(combined)
    ):
        return {
            "source": "output-zero-check",
            "status": "observed",
            "executed": 0,
            "passed": 0,
            "failed": 0,
            "skipped": 0,
            "unknown": 0,
        }
    cargo_hits = _CARGO_RESULT_RE.findall(combined)
    if cargo_hits and all(int(p) == 0 and int(f) == 0 for p, f in cargo_hits):
        return {
            "source": "output-zero-check",
            "status": "observed",
            "executed": 0,
            "passed": 0,
            "failed": 0,
            "skipped": 0,
            "unknown": 0,
        }
    if _GO_NO_TESTS_RE.search(combined) and not _GO_PASS_LINE_RE.search(combined):
        has_real_ok = any(
            not _GO_NO_TESTS_RE.search(ln)
            for ln in _GO_OK_PKG_RE.findall(combined)
        )
        if not has_real_ok:
            return {
                "source": "output-zero-check",
                "status": "observed",
                "executed": 0,
                "passed": 0,
                "failed": 0,
                "skipped": 0,
                "unknown": 0,
            }
    return None


def public_execution(info: dict[str, Any] | None) -> dict[str, Any]:
    """Return compact JSON-serializable execution metadata without giant test name arrays."""
    if not info:
        return _unobserved("none")
    out = {k: v for k, v in info.items() if k not in ("executed_tests", "failed_tests")}
    if "executed_tests" in info:
        out["observed_test_count"] = len(info["executed_tests"])
    return out


def evaluate_execution(
    info: dict[str, Any] | None,
    *,
    label: str,
    require_execution: bool,
    min_executed: int | None,
    require_tests: tuple[str, ...] | list[str],
) -> tuple[str | None, dict[str, Any] | None]:
    """Validate execution counts and test identity. Returns (error_reason, warning_dict)."""
    effective_require = require_execution or (min_executed is not None) or bool(require_tests)
    if info is None or info.get("status") != "observed":
        if effective_require:
            status = info.get("status", "unobserved") if info else "unobserved"
            extra = f": {info['error']}" if info and info.get("error") else ""
            return f"{label} execution count {status}{extra}", None
        return None, None

    executed = info.get("executed")
    skipped = info.get("skipped") or 0
    if executed == 0:
        return f"{label} executed 0 tests (skipped={skipped})", None
    if min_executed is not None and isinstance(executed, int) and executed < min_executed:
        return f"{label} executed {executed} test(s), fewer than --min-executed {min_executed}", None
    if require_tests:
        names = info.get("executed_tests")
        if names is None:
            return f"{label} report source {info.get('source')!r} did not provide executed test names for --require-test", None
        missing = [pat for pat in require_tests if not any(pat in name for name in names)]
        if missing:
            return f"{label} did not execute required test(s): {', '.join(missing)}", None

    warning = None
    if isinstance(executed, int) and executed > 0 and skipped > 0:
        ratio = skipped / (executed + skipped)
        if ratio >= 0.5:
            warning = {
                "code": "high_skip_ratio",
                "executed": executed,
                "skipped": skipped,
                "ratio": round(ratio, 4),
            }
    return None, warning
