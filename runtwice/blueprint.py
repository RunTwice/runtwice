"""Validate and execute cost-tiered project verification blueprints with failure capture."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import re
import signal
import subprocess
import time

from .guidance import TOPIC_MAP

VALID_KINDS = ("runtwice", "project_native", "oss_tool")
VALID_TIERS = ("fast", "gate", "soak")
ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def _nonempty(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _unique_object(pairs: list[tuple[str, object]]) -> dict:
    out: dict = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"duplicate JSON key: {k!r}")
        out[k] = v
    return out


def validate_blueprint(path: str | os.PathLike) -> dict:
    """Strictly validate a project verification blueprint JSON file."""
    bp_path = Path(path).resolve()
    try:
        raw = bp_path.read_bytes()
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object)
    except (OSError, ValueError) as exc:
        return {"verdict": "invalid", "reason": str(exc), "path": str(bp_path)}

    if not isinstance(data, dict):
        return {"verdict": "invalid", "reason": "blueprint root must be a JSON object", "path": str(bp_path)}

    allowed_top = {
        "schema", "project", "intent", "leverage_points",
        "oss_recommendations", "rejected_tools", "checks",
    }
    extra_top = set(data.keys()) - allowed_top
    if extra_top:
        return {"verdict": "invalid", "reason": f"unknown blueprint field(s): {sorted(extra_top)}", "path": str(bp_path)}

    if data.get("schema") != 1:
        return {"verdict": "invalid", "reason": "schema must be integer 1", "path": str(bp_path)}
    if not _nonempty(data.get("project")):
        return {"verdict": "invalid", "reason": "project must be a nonempty string", "path": str(bp_path)}
    if not _nonempty(data.get("intent")):
        return {"verdict": "invalid", "reason": "intent must be a nonempty string", "path": str(bp_path)}

    lp = data.get("leverage_points")
    if not isinstance(lp, list) or not lp or not all(_nonempty(x) for x in lp):
        return {"verdict": "invalid", "reason": "leverage_points must be a nonempty array of strings", "path": str(bp_path)}

    oss_recs = data.get("oss_recommendations", [])
    if not isinstance(oss_recs, list):
        return {"verdict": "invalid", "reason": "oss_recommendations must be an array", "path": str(bp_path)}
    for idx, item in enumerate(oss_recs):
        if not isinstance(item, dict) or not all(_nonempty(item.get(k)) for k in ("tool", "purpose", "search_or_install")):
            return {
                "verdict": "invalid",
                "reason": f"oss_recommendations[{idx}] requires nonempty tool, purpose, and search_or_install",
                "path": str(bp_path),
            }

    rejected = data.get("rejected_tools", [])
    if not isinstance(rejected, list):
        return {"verdict": "invalid", "reason": "rejected_tools must be an array", "path": str(bp_path)}
    for idx, item in enumerate(rejected):
        if not isinstance(item, dict) or not all(_nonempty(item.get(k)) for k in ("tool", "reason")):
            return {
                "verdict": "invalid",
                "reason": f"rejected_tools[{idx}] requires nonempty tool and reason",
                "path": str(bp_path),
            }

    checks = data.get("checks")
    if not isinstance(checks, list) or not checks:
        return {"verdict": "invalid", "reason": "checks must be a nonempty array", "path": str(bp_path)}

    seen_ids: set[str] = set()
    allowed_check = {"id", "topic", "kind", "tier", "why", "command", "cwd", "budget_seconds"}
    for idx, chk in enumerate(checks):
        if not isinstance(chk, dict):
            return {"verdict": "invalid", "reason": f"checks[{idx}] must be an object", "path": str(bp_path)}
        extra_c = set(chk.keys()) - allowed_check
        if extra_c:
            return {"verdict": "invalid", "reason": f"checks[{idx}] has unknown field(s): {sorted(extra_c)}", "path": str(bp_path)}
        cid = chk.get("id")
        if not _nonempty(cid) or not re.match(r"^[A-Za-z0-9._-]+$", cid):
            return {"verdict": "invalid", "reason": f"checks[{idx}].id must be a safe identifier", "path": str(bp_path)}
        if cid in seen_ids:
            return {"verdict": "invalid", "reason": f"duplicate check id: {cid!r}", "path": str(bp_path)}
        seen_ids.add(cid)

        topic = chk.get("topic")
        if topic not in TOPIC_MAP:
            return {"verdict": "invalid", "reason": f"checks[{idx}].topic {topic!r} not in {sorted(TOPIC_MAP)}", "path": str(bp_path)}
        kind = chk.get("kind")
        if kind not in VALID_KINDS:
            return {"verdict": "invalid", "reason": f"checks[{idx}].kind must be one of {VALID_KINDS}", "path": str(bp_path)}
        tier = chk.get("tier", "gate")
        if tier not in VALID_TIERS:
            return {"verdict": "invalid", "reason": f"checks[{idx}].tier must be one of {VALID_TIERS}", "path": str(bp_path)}
        if not _nonempty(chk.get("why")):
            return {"verdict": "invalid", "reason": f"checks[{idx}].why must be a nonempty string", "path": str(bp_path)}
        if not _nonempty(chk.get("command")):
            return {"verdict": "invalid", "reason": f"checks[{idx}].command must be a nonempty string", "path": str(bp_path)}
        if "cwd" in chk and not _nonempty(chk.get("cwd")):
            return {"verdict": "invalid", "reason": f"checks[{idx}].cwd must be a nonempty string when set", "path": str(bp_path)}
        budget = chk.get("budget_seconds")
        if type(budget) not in (int, float) or not math.isfinite(budget) or budget <= 0:
            return {"verdict": "invalid", "reason": f"checks[{idx}].budget_seconds must be a positive number", "path": str(bp_path)}

    return {
        "verdict": "pass",
        "reason": f"valid blueprint with {len(checks)} check(s)",
        "path": str(bp_path),
        "blueprint": data,
    }


def _exec_check(cmd: str, cwd: Path, budget_s: float) -> tuple[str, int | None, float, str]:
    start = time.perf_counter()
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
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
        out, err = proc.communicate(timeout=budget_s)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        out, err = proc.communicate()
        elapsed = time.perf_counter() - start
        raw = ANSI_RE.sub("", (out or "") + ("\n" + err if err else ""))
        tail = "\n".join([l for l in raw.splitlines() if l.strip()][-10:])
        return "timeout", None, elapsed, tail or f"timed out after {budget_s}s"

    elapsed = time.perf_counter() - start
    raw = ANSI_RE.sub("", (out or "") + ("\n" + err if err else ""))
    tail = "\n".join([l for l in raw.splitlines() if l.strip()][-12:])
    if proc.returncode == 0:
        return "pass", 0, elapsed, tail
    if proc.returncode == 2:
        return "inconclusive", 2, elapsed, tail
    return "fail", proc.returncode, elapsed, tail


def _write_failure_bundle(dest_dir: Path, project: str, chk: dict, cwd: Path, rec: dict) -> str:
    dest_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_file = dest_dir / f"{ts}-{chk['id']}.json"
    payload = {
        "timestamp_utc": ts,
        "project": project,
        "check_id": chk["id"],
        "topic": chk["topic"],
        "kind": chk["kind"],
        "tier": chk.get("tier", "gate"),
        "why": chk["why"],
        "command": chk["command"],
        "cwd": str(cwd),
        "budget_seconds": chk["budget_seconds"],
        "status": rec["status"],
        "exit_code": rec["exit_code"],
        "seconds": rec["seconds"],
        "excerpt": rec["excerpt"],
    }
    out_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return str(out_file)


def run_blueprint(
    path: str | os.PathLike,
    *,
    workdir: str | os.PathLike | None = None,
    only: str | None = None,
    tier: str | None = None,
    save_failures_dir: str | os.PathLike | None = None,
) -> dict:
    """Execute selected checks in a validated blueprint under their budgets."""
    check_res = validate_blueprint(path)
    if check_res["verdict"] != "pass":
        return check_res

    bp = check_res["blueprint"]
    base_dir = Path(workdir).resolve() if workdir else Path(path).resolve().parent
    checks = list(bp["checks"])
    if tier:
        if tier not in VALID_TIERS:
            return {"verdict": "invalid", "reason": f"tier must be one of {VALID_TIERS}", "path": check_res["path"]}
        checks = [c for c in checks if c.get("tier", "gate") == tier]
        if not checks:
            return {
                "verdict": "inconclusive",
                "reason": f"no checks matched tier {tier!r}",
                "project": bp["project"],
                "tier": tier,
                "results": [],
            }
    if only:
        checks = [c for c in checks if c["id"] == only]
        if not checks:
            return {"verdict": "invalid", "reason": f"check id not found in blueprint: {only!r}", "path": check_res["path"]}

    fail_dir = Path(save_failures_dir).resolve() if save_failures_dir else None
    started = time.perf_counter()
    results = []
    saved_bundles: list[str] = []

    for chk in checks:
        raw_cwd = chk.get("cwd")
        if raw_cwd:
            c_dir = Path(raw_cwd) if Path(raw_cwd).is_absolute() else (base_dir / raw_cwd).resolve()
        else:
            c_dir = base_dir
        if not c_dir.is_dir():
            rec = {
                "id": chk["id"],
                "topic": chk["topic"],
                "kind": chk["kind"],
                "tier": chk.get("tier", "gate"),
                "why": chk["why"],
                "status": "invalid",
                "exit_code": None,
                "seconds": 0.0,
                "excerpt": f"working directory does not exist: {c_dir}",
            }
        else:
            status, code, secs, excerpt = _exec_check(chk["command"], c_dir, float(chk["budget_seconds"]))
            rec = {
                "id": chk["id"],
                "topic": chk["topic"],
                "kind": chk["kind"],
                "tier": chk.get("tier", "gate"),
                "why": chk["why"],
                "status": status,
                "exit_code": code,
                "seconds": round(secs, 4),
                "excerpt": excerpt,
            }
        if fail_dir is not None and rec["status"] != "pass":
            bundle_path = _write_failure_bundle(fail_dir, bp["project"], chk, c_dir, rec)
            rec["failure_bundle"] = bundle_path
            saved_bundles.append(bundle_path)
        results.append(rec)

    statuses = [r["status"] for r in results]
    if any(s == "fail" for s in statuses):
        verdict = "fail"
        reason = f"{statuses.count('fail')} check(s) failed out of {len(results)}"
    elif any(s in ("timeout", "invalid", "inconclusive") for s in statuses):
        verdict = "inconclusive"
        reason = f"{sum(s != 'pass' for s in statuses)} check(s) did not cleanly pass (statuses={statuses})"
    else:
        verdict = "pass"
        reason = f"all {len(results)} tailored check(s) passed"

    return {
        "verdict": verdict,
        "reason": reason,
        "project": bp["project"],
        "intent": bp["intent"],
        "tier": tier,
        "leverage_points": bp["leverage_points"],
        "oss_recommendations": bp.get("oss_recommendations", []),
        "rejected_tools": bp.get("rejected_tools", []),
        "elapsed_seconds": round(time.perf_counter() - started, 4),
        "failure_bundles": saved_bundles,
        "results": results,
    }
