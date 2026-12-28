"""Cross-language anti-false-green DST receipt auditor, runner, and SHA-256 replayer."""

from __future__ import annotations

import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from ._process import stop_command

EXCLUDED_DIRS = {
    ".git", ".hg", ".svn", ".venv", "venv", "node_modules", "__pycache__",
    ".mypy_cache", ".pytest_cache", ".ruff_cache", ".runtwice", ".temp",
    "dist", "build", "target",
}


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _valid_timeout(value: float) -> bool:
    return not isinstance(value, bool) and isinstance(value, (int, float)) and 0 < value < math.inf


def _output_path(value: str | os.PathLike[str]) -> Path:
    path = Path(value).resolve()
    if path.exists() and not path.is_file():
        raise ValueError(f"expected an output file: {path}")
    if path.parent.exists() and not path.parent.is_dir():
        raise ValueError(f"output parent is not a directory: {path.parent}")
    return path


def _no_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"duplicate JSON key: {k!r}")
        obj[k] = v
    return obj


def _strict_float(token: str) -> float:
    val = float(token)
    if not math.isfinite(val):
        raise ValueError(f"non-finite JSON number: {token!r}")
    return val


def _parse_json_strict(raw: bytes | str) -> Any:
    text = raw.decode("utf-8") if isinstance(raw, (bytes, bytearray)) else raw
    return json.loads(
        text,
        object_pairs_hook=_no_duplicate_keys,
        parse_float=_strict_float,
        parse_constant=_strict_float,
    )


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def _iter_files(target: Path) -> list[Path]:
    if target.is_file():
        return [target]
    if not target.is_dir():
        return []
    out: list[Path] = []
    for root_dir, dirnames, filenames in os.walk(target):
        dirnames[:] = sorted(d for d in dirnames if d not in EXCLUDED_DIRS)
        root_p = Path(root_dir)
        for name in sorted(filenames):
            fp = root_p / name
            if fp.is_file():
                out.append(fp)
    return out


def _digest_key(file_path: Path, cwd: Path) -> str:
    resolved = file_path.resolve()
    try:
        return resolved.relative_to(cwd.resolve()).as_posix()
    except ValueError:
        return resolved.as_posix()


def _collect_input_digests(paths: list[str | os.PathLike[str]] | tuple[str | os.PathLike[str], ...], cwd: Path) -> dict[str, str]:
    digests: dict[str, str] = {}
    for raw in paths:
        p = Path(raw)
        candidate = p if p.is_absolute() else (cwd / p)
        if not candidate.exists():
            raise ValueError(f"input path does not exist: {raw}")
        files = _iter_files(candidate)
        if not files:
            raise ValueError(f"input path contains 0 files: {raw}")
        for fp in files:
            key = _digest_key(fp, cwd)
            digests[key] = _sha256_file(fp)
    return dict(sorted(digests.items()))


def _load_receipt_obj(source: str | os.PathLike[str] | dict[str, Any]) -> dict[str, Any]:
    if isinstance(source, dict):
        return source
    raw_s = str(source)
    if raw_s == "-":
        data = _parse_json_strict(sys.stdin.buffer.read())
    else:
        data = _parse_json_strict(Path(raw_s).read_bytes())
    if not isinstance(data, dict):
        raise ValueError("receipt JSON must be an object")
    return data


def _check_nonneg_int(receipt: dict[str, Any], field: str, *, required: bool) -> tuple[int | None, str | None]:
    if field not in receipt:
        if required:
            return None, f"missing required integer field: {field}"
        return None, None
    val = receipt[field]
    if not _is_int(val) or val < 0:
        return None, f"field {field!r} must be a non-negative integer (got {val!r})"
    return val, None


def audit_receipt(
    source: str | os.PathLike[str] | dict[str, Any],
    *,
    min_seeds: int = 1,
    require_faults: bool = False,
    require_fault_sites: tuple[str, ...] | list[str] = (),
    require_trace_hash: bool = False,
) -> dict[str, Any]:
    """Audit a simulation or fault-injection receipt JSON against structural and counter gates."""
    if not _is_int(min_seeds) or min_seeds < 1:
        return {"verdict": "invalid", "reason": f"min_seeds must be >= 1 (got {min_seeds!r})", "gate_errors": []}
    try:
        receipt = _load_receipt_obj(source)
    except (OSError, ValueError, UnicodeDecodeError) as exc:
        return {"verdict": "invalid", "reason": f"invalid receipt: {exc}", "gate_errors": []}

    schema_errors: list[str] = []
    executed, err = _check_nonneg_int(receipt, "executed_seeds", required=True)
    if err:
        schema_errors.append(err)
    sut_calls, err = _check_nonneg_int(receipt, "sut_calls", required=True)
    if err:
        schema_errors.append(err)
    oracle_checks, err = _check_nonneg_int(receipt, "oracle_checks", required=True)
    if err:
        schema_errors.append(err)

    passed_seeds, err = _check_nonneg_int(receipt, "passed_seeds", required=False)
    if err:
        schema_errors.append(err)
    failed_seeds, err = _check_nonneg_int(receipt, "failed_seeds", required=False)
    if err:
        schema_errors.append(err)
    total_fault_checks, err = _check_nonneg_int(receipt, "total_fault_checks", required=False)
    if err:
        schema_errors.append(err)
    total_faults, err = _check_nonneg_int(receipt, "total_faults", required=False)
    if err:
        schema_errors.append(err)

    if "fault_sites" in receipt and receipt["fault_sites"] is not None:
        fs = receipt["fault_sites"]
        if not isinstance(fs, dict) or any(not isinstance(k, str) or not _is_int(v) or v < 0 for k, v in fs.items()):
            schema_errors.append("field 'fault_sites' must be an object mapping site names to non-negative integers")

    if "sample_trace_hashes" in receipt and receipt["sample_trace_hashes"] is not None:
        sth = receipt["sample_trace_hashes"]
        if not isinstance(sth, dict) or any(not isinstance(k, str) or not isinstance(v, str) for k, v in sth.items()):
            schema_errors.append("field 'sample_trace_hashes' must be an object mapping seed ids to hash strings")

    fail_hash = receipt.get("failure_trace_hash")
    if fail_hash is not None and not isinstance(fail_hash, str):
        schema_errors.append("field 'failure_trace_hash' must be a string or null")

    if schema_errors:
        return {
            "verdict": "invalid",
            "reason": "; ".join(schema_errors),
            "gate_errors": schema_errors,
            "receipt": receipt,
        }

    assert executed is not None and sut_calls is not None and oracle_checks is not None

    gate_errors: list[str] = []
    if passed_seeds is not None and failed_seeds is not None and passed_seeds + failed_seeds != executed:
        gate_errors.append(
            f"counter_inconsistency: passed_seeds ({passed_seeds}) + failed_seeds ({failed_seeds}) != executed_seeds ({executed})"
        )

    if executed < min_seeds:
        gate_errors.append(f"executed_seeds ({executed}) < min_seeds ({min_seeds})")
    if sut_calls <= 0:
        gate_errors.append("sut_calls == 0 (driver never recorded real SUT execution)")
    if oracle_checks <= 0:
        gate_errors.append("oracle_checks == 0 (driver never recorded independent oracle checks)")

    afg_err = receipt.get("anti_false_green_error")
    if afg_err:
        gate_errors.append(str(afg_err))

    faults_count = total_faults if total_faults is not None else 0
    if require_faults and faults_count <= 0:
        gate_errors.append("no_faults_injected: --require-faults set but total_faults == 0")

    fault_sites = receipt.get("fault_sites") if isinstance(receipt.get("fault_sites"), dict) else {}
    for site in require_fault_sites:
        cnt = fault_sites.get(site, 0)
        if not _is_int(cnt) or cnt <= 0:
            gate_errors.append(f"required_fault_site_unhit: {site} (count={cnt})")

    sample_hashes = receipt.get("sample_trace_hashes") if isinstance(receipt.get("sample_trace_hashes"), dict) else {}
    has_samples = any(seed.strip() and value.strip() for seed, value in sample_hashes.items())
    has_trace_hash = has_samples or (isinstance(fail_hash, str) and bool(fail_hash.strip()))
    if require_trace_hash and not has_trace_hash:
        gate_errors.append("missing_trace_hash: --require-trace-hash set but no trace hashes recorded")

    has_real_failure = (failed_seeds is not None and failed_seeds > 0) or (
        receipt.get("first_failing_seed") is not None and bool(receipt.get("failure_reason"))
    )

    summary = {
        "language": receipt.get("language"),
        "engine": receipt.get("engine"),
        "executed_seeds": executed,
        "passed_seeds": passed_seeds,
        "failed_seeds": failed_seeds,
        "sut_calls": sut_calls,
        "oracle_checks": oracle_checks,
        "total_fault_checks": total_fault_checks,
        "total_faults": faults_count,
        "has_trace_hash": has_trace_hash,
    }

    if has_real_failure:
        reason = f"DST caught failure on seed={receipt.get('first_failing_seed')}: {receipt.get('failure_reason') or 'failed_seeds > 0'}"
        return {"verdict": "fail", "reason": reason, "gate_errors": gate_errors, "summary": summary, "receipt": receipt}

    if gate_errors:
        return {
            "verdict": "false_green_rejected",
            "reason": "; ".join(gate_errors),
            "gate_errors": gate_errors,
            "summary": summary,
            "receipt": receipt,
        }

    return {
        "verdict": "pass",
        "reason": f"verified {executed} seeds, {sut_calls} sut_calls, {oracle_checks} oracle_checks, {faults_count} faults",
        "gate_errors": [],
        "summary": summary,
        "receipt": receipt,
    }


def _exec_once(cmd_tpl: str, cwd: Path, rec_path: Path, timeout_s: float, *, seed: Any = None) -> tuple[int | None, str, str, float, bool]:
    # Critical anti-false-green guard: never allow a stale receipt from a prior run to survive.
    rec_path.unlink(missing_ok=True)
    rec_path.parent.mkdir(parents=True, exist_ok=True)

    rendered = cmd_tpl.replace("{receipt}", str(rec_path.resolve()))
    if seed is not None:
        rendered = rendered.replace("{seed}", str(seed))

    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["RUNTWICE_DST_RECEIPT"] = str(rec_path.resolve())
    if seed is not None:
        env["RUNTWICE_DST_SEED"] = str(seed)

    t0 = time.perf_counter()
    proc = subprocess.Popen(
        rendered,
        shell=True,
        cwd=str(cwd),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        errors="replace",
        start_new_session=os.name != "nt",
    )
    try:
        out, err = proc.communicate(timeout=timeout_s)
    except subprocess.TimeoutExpired:
        stop_command(proc)
        return None, "", f"timed out after {timeout_s:.2f}s", time.perf_counter() - t0, True
    return proc.returncode, out, err, time.perf_counter() - t0, False


def _tail(text: str, n: int = 12) -> str:
    lines = [ln.rstrip() for ln in text.splitlines() if ln.strip()]
    return "\n".join(lines[-n:])[:1000]


def _try_load_receipt(rec_path: Path) -> tuple[dict[str, Any] | None, str | None]:
    if not rec_path.is_file():
        return None, None
    try:
        return _load_receipt_obj(rec_path), None
    except (OSError, ValueError, UnicodeDecodeError) as exc:
        return None, str(exc)


def _compare_hashes(rec1: dict[str, Any], rec2: dict[str, Any]) -> list[str]:
    diffs: list[str] = []
    h1 = rec1.get("sample_trace_hashes") if isinstance(rec1.get("sample_trace_hashes"), dict) else {}
    h2 = rec2.get("sample_trace_hashes") if isinstance(rec2.get("sample_trace_hashes"), dict) else {}
    if h1 or h2:
        keys = sorted(set(h1.keys()) | set(h2.keys()))
        for k in keys:
            if h1.get(k) != h2.get(k):
                diffs.append(f"seed {k}: {h1.get(k)!r} != {h2.get(k)!r}")
    f1 = rec1.get("failure_trace_hash")
    f2 = rec2.get("failure_trace_hash")
    if f1 or f2:
        if f1 != f2:
            diffs.append(f"failure_trace_hash: {f1!r} != {f2!r}")
    if not h1 and not h2 and not f1 and not f2:
        diffs.append("no trace hashes present in either run")
    return diffs


def run_dst(
    cmd: str,
    *,
    receipt_path: str | os.PathLike[str] | None = None,
    cwd: str | os.PathLike[str] = ".",
    sut_paths: tuple[str, ...] | list[str] = (),
    driver_paths: tuple[str, ...] | list[str] = (),
    min_seeds: int = 1,
    require_faults: bool = False,
    require_fault_sites: tuple[str, ...] | list[str] = (),
    require_trace_hash: bool = False,
    determinism_check: bool = False,
    bundle_out: str | os.PathLike[str] | None = None,
    replay_cmd: str | None = None,
    timeout_s: float = 120.0,
) -> dict[str, Any]:
    """Run any language's DST command, enforce anti-false-green receipt checks, and seal failure bundles."""
    if not cmd or not cmd.strip():
        return {"verdict": "invalid", "reason": "cmd must be non-empty"}
    if not _is_int(min_seeds) or min_seeds < 1:
        return {"verdict": "invalid", "reason": f"min_seeds must be >= 1 (got {min_seeds!r})"}
    if not _valid_timeout(timeout_s):
        return {"verdict": "invalid", "reason": f"timeout_s must be finite and > 0 (got {timeout_s!r})"}

    try:
        cwd_p = Path(cwd).resolve()
        if not cwd_p.is_dir():
            return {"verdict": "invalid", "reason": f"cwd is not a directory: {cwd}"}
        receipt_out = _output_path(receipt_path) if receipt_path is not None else None
        bundle_path = _output_path(bundle_out) if bundle_out is not None else None
        if receipt_out is not None and receipt_out == bundle_path:
            return {"verdict": "invalid", "reason": "--receipt and --bundle-out need distinct output files"}
        input_digests = _collect_input_digests([*sut_paths, *driver_paths], cwd_p)
    except (OSError, ValueError, RuntimeError) as exc:
        return {"verdict": "invalid", "reason": str(exc)}

    def check_receipt(data: dict[str, Any]) -> dict[str, Any]:
        return audit_receipt(
            data,
            min_seeds=min_seeds,
            require_faults=require_faults,
            require_fault_sites=require_fault_sites,
            require_trace_hash=require_trace_hash or determinism_check,
        )

    started = time.perf_counter()

    def report(verdict: str, reason: str, *, run: int = 1, **details: Any) -> dict[str, Any]:
        if determinism_check or verdict == "pass":
            details["determinism_verified"] = determinism_check and verdict == "pass"
        if determinism_check and verdict != "pass":
            details["failed_run"] = run
        return {
            "verdict": verdict,
            "reason": reason,
            "input_digests": input_digests,
            "elapsed_seconds": round(time.perf_counter() - started, 4),
            **details,
        }

    with tempfile.TemporaryDirectory(prefix="runtwice-dst-") as td:
        rec_p = receipt_out or (Path(td) / "receipt.json")
        try:
            rc, _out, err, _sec, timed_out = _exec_once(cmd, cwd_p, rec_p, timeout_s)
        except OSError as exc:
            return report("invalid", f"could not start run or prepare receipt: {exc}")
        if timed_out:
            return report("inconclusive", err)

        receipt, parse_err = _try_load_receipt(rec_p)
        if rc != 0:
            bundle_written: str | None = None
            first_seed = receipt.get("first_failing_seed") if receipt else None
            fail_reason = (receipt.get("failure_reason") if receipt else None) or _tail(err) or f"command exited {rc}"
            fail_hash = receipt.get("failure_trace_hash") if receipt else None
            shrunk_ops = receipt.get("shrunk_ops") if receipt else None
            if bundle_path is not None:
                bundle = {
                    "schema_version": 1,
                    "cmd": cmd,
                    "replay_cmd": replay_cmd,
                    "cwd": str(cwd_p),
                    "first_failing_seed": first_seed,
                    "failure_reason": fail_reason,
                    "failure_trace_hash": fail_hash,
                    "shrunk_ops": shrunk_ops,
                    "input_digests": input_digests,
                    "min_seeds": min_seeds,
                    "require_faults": require_faults,
                    "require_fault_sites": list(require_fault_sites),
                    "returncode": rc,
                    "receipt": receipt,
                }
                try:
                    bundle_path.parent.mkdir(parents=True, exist_ok=True)
                    bundle_path.write_text(json.dumps(bundle, indent=2) + "\n", encoding="utf-8")
                except OSError as exc:
                    return report("invalid", f"could not write failure bundle: {exc}", returncode=rc, receipt=receipt)
                bundle_written = str(bundle_path)
            return report(
                "fail", f"DST command failed (exit {rc}): {fail_reason}",
                returncode=rc, bundle_path=bundle_written, receipt=receipt,
                receipt_parse_error=parse_err, stderr_tail=_tail(err),
            )

        if parse_err is not None:
            return report(
                "false_green_rejected", f"invalid receipt despite exit code 0: {parse_err}",
                gate_errors=[f"invalid receipt JSON: {parse_err}"],
            )

        if receipt is None:
            msg = "missing receipt.json despite exit code 0"
            return report("false_green_rejected", msg, gate_errors=[msg])

        audit = check_receipt(receipt)
        evidence = {"audit": audit, "receipt": receipt}
        if audit["verdict"] != "pass" or not determinism_check:
            return report(audit["verdict"], audit["reason"], gate_errors=audit["gate_errors"], **evidence)

        # Keep the first receipt intact even when the caller supplied --receipt.
        rec2_p = Path(td) / "receipt_run2.json"
        try:
            rc2, _out2, err2, _sec2, timed_out2 = _exec_once(cmd, cwd_p, rec2_p, timeout_s)
        except OSError as exc:
            return report("invalid", f"could not start run 2 or prepare receipt: {exc}", run=2, **evidence)
        if timed_out2:
            return report("nondeterministic", f"determinism check run 2 {err2}", run=2, **evidence)

        receipt2, parse_err2 = _try_load_receipt(rec2_p)
        if receipt2 is not None:
            evidence["second_audit"] = check_receipt(receipt2)
        if rc2 != 0:
            return report(
                "nondeterministic", f"determinism check run 2 exited {rc2} after run 1 passed",
                run=2, returncode=rc2, stderr_tail=_tail(err2), **evidence,
            )
        if receipt2 is None:
            return report(
                "nondeterministic", f"determinism check run 2 produced missing/invalid receipt: {parse_err2 or 'missing'}",
                run=2, **evidence,
            )

        second = evidence["second_audit"]
        if second["verdict"] != "pass":
            return report(
                second["verdict"], f"determinism check run 2: {second['reason']}",
                run=2, gate_errors=second["gate_errors"], **evidence,
            )

        diffs = _compare_hashes(receipt, receipt2)
        if diffs:
            return report(
                "nondeterministic", f"determinism check run 2: trace hash mismatch across identical runs: {'; '.join(diffs[:5])}",
                run=2, hash_diffs=diffs, **evidence,
            )

        return report("pass", audit["reason"] + " (determinism verified)", gate_errors=[], **evidence)


def _check_drift(orig_digests: dict[str, str], cwd: Path) -> list[dict[str, str]]:
    drifted: list[dict[str, str]] = []
    for key, expected in sorted(orig_digests.items()):
        p = Path(key)
        candidate = p if p.is_absolute() else (cwd / p)
        if not candidate.is_file():
            drifted.append({"path": key, "reason": "missing"})
            continue
        actual = _sha256_file(candidate)
        if actual != expected:
            drifted.append({"path": key, "reason": "modified", "expected": expected, "actual": actual})
    return drifted


def replay_dst(
    bundle_path: str | os.PathLike[str],
    *,
    cmd_override: str | None = None,
    cwd_override: str | os.PathLike[str] | None = None,
    timeout_s: float = 120.0,
) -> dict[str, Any]:
    """Verify input SHA-256 digests and replay a sealed DST failure bundle with anti-cheating checks."""
    if not _valid_timeout(timeout_s):
        return {"verdict": "invalid", "reason": f"timeout_s must be finite and > 0 (got {timeout_s!r})"}

    try:
        bundle = _parse_json_strict(Path(bundle_path).read_bytes())
    except (OSError, ValueError, UnicodeDecodeError) as exc:
        return {"verdict": "invalid", "reason": f"invalid bundle: {exc}"}
    if not isinstance(bundle, dict):
        return {"verdict": "invalid", "reason": "failure bundle JSON must be an object"}
    if bundle.get("failure_trace_hash") is not None and not isinstance(bundle["failure_trace_hash"], str):
        return {"verdict": "invalid", "reason": "bundle failure_trace_hash must be a string or null"}

    cwd_raw = cwd_override if cwd_override is not None else (bundle.get("cwd") or ".")

    replay_cmd = cmd_override or bundle.get("replay_cmd") or bundle.get("cmd")
    if not isinstance(replay_cmd, str) or not replay_cmd.strip():
        return {"verdict": "invalid", "reason": "bundle has no replay_cmd/cmd; pass --cmd"}

    orig_digests = bundle.get("input_digests") or {}
    if not isinstance(orig_digests, dict):
        return {"verdict": "invalid", "reason": "bundle input_digests must be an object"}
    try:
        cwd_p = Path(cwd_raw).resolve()
        if not cwd_p.is_dir():
            return {"verdict": "invalid", "reason": f"replay cwd is not a directory: {cwd_raw}"}
        drifted = _check_drift(orig_digests, cwd_p)
    except (OSError, TypeError, ValueError, RuntimeError) as exc:
        return {"verdict": "invalid", "reason": f"invalid replay inputs: {exc}"}

    seed = bundle.get("first_failing_seed")
    orig_hash = bundle.get("failure_trace_hash") or bundle.get("trace_hash")

    with tempfile.TemporaryDirectory(prefix="runtwice-dst-replay-") as td:
        rec_p = Path(td) / "replay_receipt.json"
        try:
            rc, _out, err, elapsed, timed_out = _exec_once(replay_cmd, cwd_p, rec_p, timeout_s, seed=seed)
        except OSError as exc:
            return {"verdict": "invalid", "reason": f"could not start replay or prepare receipt: {exc}"}
        if timed_out:
            return {
                "verdict": "inconclusive",
                "replay_status": "TIMEOUT",
                "reason": err,
                "seed": seed,
                "drifted_inputs": drifted,
                "elapsed_seconds": round(elapsed, 4),
            }
        receipt, parse_err = _try_load_receipt(rec_p)

    replay_failed = (rc != 0) or (
        isinstance(receipt, dict)
        and _is_int(receipt.get("failed_seeds"))
        and receipt["failed_seeds"] > 0
    )
    replay_hash = receipt.get("failure_trace_hash") if isinstance(receipt, dict) else None
    if replay_hash is not None and not isinstance(replay_hash, str):
        return {"verdict": "invalid", "reason": "replay failure_trace_hash must be a string or null"}

    if replay_failed:
        if not drifted and orig_hash and replay_hash and orig_hash != replay_hash:
            return {
                "verdict": "nondeterministic",
                "replay_status": "TRACE_HASH_MISMATCH",
                "reason": f"unchanged inputs reproduced a different trace_hash ({orig_hash!r} != {replay_hash!r})",
                "seed": seed,
                "original_trace_hash": orig_hash,
                "replay_trace_hash": replay_hash,
                "drifted_inputs": drifted,
                "returncode": rc,
                "elapsed_seconds": round(elapsed, 4),
            }
        if not drifted:
            return {
                "verdict": "reproduced",
                "replay_status": "REPRODUCED_VERIFIED",
                "reason": f"reproduced failure on seed={seed} with identical input digests",
                "seed": seed,
                "original_trace_hash": orig_hash,
                "replay_trace_hash": replay_hash,
                "drifted_inputs": [],
                "returncode": rc,
                "elapsed_seconds": round(elapsed, 4),
            }
        return {
            "verdict": "reproduced_drifted",
            "replay_status": "REPRODUCED_DRIFTED_INPUTS",
            "reason": f"failure still reproduces on seed={seed} after {len(drifted)} input file(s) changed",
            "seed": seed,
            "original_trace_hash": orig_hash,
            "replay_trace_hash": replay_hash,
            "drifted_inputs": drifted,
            "returncode": rc,
            "elapsed_seconds": round(elapsed, 4),
        }

    # Replay exited 0 and reported no failed seeds.
    if not drifted:
        return {
            "verdict": "nondeterministic",
            "replay_status": "NOT_REPRODUCED_NONDETERMINISTIC",
            "reason": f"failure did NOT reproduce on seed={seed} despite unchanged input digests",
            "seed": seed,
            "original_trace_hash": orig_hash,
            "replay_trace_hash": replay_hash,
            "drifted_inputs": [],
            "returncode": rc,
            "elapsed_seconds": round(elapsed, 4),
        }

    # Inputs changed and run passed: enforce anti-cheating receipt audit so agents cannot
    # pass replay by deleting assertions or skipping SUT execution.
    if parse_err is not None or receipt is None:
        return {
            "verdict": "false_green_rejected",
            "replay_status": "FALSE_GREEN_REJECTED",
            "reason": f"replay passed after edits but receipt is missing/invalid: {parse_err or 'missing receipt.json'}",
            "seed": seed,
            "drifted_inputs": drifted,
            "returncode": rc,
            "stderr_tail": _tail(err),
            "elapsed_seconds": round(elapsed, 4),
        }

    post_audit = audit_receipt(receipt, min_seeds=1, require_faults=False)
    if post_audit["verdict"] != "pass":
        return {
            "verdict": "false_green_rejected",
            "replay_status": "FALSE_GREEN_REJECTED",
            "reason": f"replay passed after edits but failed anti-false-green audit: {post_audit['reason']}",
            "seed": seed,
            "drifted_inputs": drifted,
            "audit": post_audit,
            "returncode": rc,
            "elapsed_seconds": round(elapsed, 4),
        }

    return {
        "verdict": "fixed",
        "replay_status": "NOT_REPRODUCED_AFTER_CHANGE",
        "reason": f"failure no longer reproduces on seed={seed} after {len(drifted)} input change(s) with verified SUT/oracle execution",
        "seed": seed,
        "drifted_inputs": drifted,
        "audit": post_audit,
        "returncode": rc,
        "elapsed_seconds": round(elapsed, 4),
    }
