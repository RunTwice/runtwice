"""Verify paired local experiments using independent schema 2 expectations."""

__version__ = "0.1.7"

import json
import math
import subprocess
import sys
import time

from .identity import directory, snapshot

CASES = ("target", "control", "missed")
TIMEOUT = 30


def _same(a, b):
    """JSON equality with distinct boolean, integer and floating-point types."""
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(_same(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    return a == b


def _object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON key")
    return result


def _number(token):
    value = float(token)
    if not math.isfinite(value):
        raise ValueError("non-finite JSON number")
    return value


def _parse(data):
    return json.loads(data.decode("utf-8"), object_pairs_hook=_object,
                      parse_float=_number, parse_constant=_number)


def _fields(value, keys, where):
    if not isinstance(value, dict) or value.keys() != set(keys):
        raise ValueError(f"{where} requires exactly {', '.join(keys)}")


def _object_field(record, key, case):
    if not isinstance(record[key], dict) or not record[key]:
        raise ValueError(f"{case}.{key} must be a nonempty object")


def _name(value):
    return isinstance(value, str) and value.strip()


def _events(value, where):
    if not isinstance(value, list) or not value or not all(map(_name, value)):
        raise ValueError(f"{where} requires a nonempty list of nonblank event names")
    if len(set(value)) != len(value):
        raise ValueError(f"{where} requires distinct event names")


def _contract(data):
    doc = _parse(data)
    _fields(doc, ("schema", "name", "cases"), "experiment.json")
    if not _same(doc["schema"], 2) or not _name(doc["name"]):
        raise ValueError("expected integer schema 2 and a nonblank name")
    cases = doc["cases"]
    _fields(cases, CASES, "cases")
    for case in CASES:
        spec = cases[case]
        objects = ["input", "expected"]
        if case == "target":
            objects.append("failure")
        _fields(spec, objects + ["required_order"], case)
        for key in objects:
            _object_field(spec, key, case)
        _events(spec["required_order"], f"{case}.required_order")
    target = cases["target"]
    if _same(target["expected"], target["failure"]):
        raise ValueError("target.failure must differ from target.expected")
    if cases["missed"]["required_order"] != target["required_order"]:
        raise ValueError("missed and target must share required_order")
    return doc


def _batch(root, subject, payload):
    command = [sys.executable, "-B", str(root / "driver.py"), "--subject", str(subject)]
    proc = subprocess.run(command, cwd=root, input=payload, capture_output=True,
                          timeout=TIMEOUT)
    if proc.returncode:
        detail = proc.stderr[:500].decode("utf-8", "replace").strip()
        raise ValueError(f"driver exited {proc.returncode} {detail}".rstrip())
    batch = _parse(proc.stdout)
    _fields(batch, CASES, "driver output")
    return batch


def _assess(case, side, spec, record, errors):
    _fields(record, ("events", "observed"), case)
    _events(record["events"], f"{case}.events")
    _object_field(record, "observed", case)
    stream = iter(record["events"])
    missing = next((event for event in spec["required_order"] if event not in stream), None)
    triggered = missing is None
    matches = _same(record["observed"], spec["expected"])
    verdict = ("pass" if matches else "fail") if triggered else "inconclusive"
    label = f"{case}/{side}"
    if case == "missed":
        if triggered:
            errors.append(f"{label} unexpectedly triggered")
    elif not triggered:
        errors.append(f"{label} missing or out of order: {missing!r}")
    key = "failure" if case == "target" and side == "before" else "expected"
    if not _same(record["observed"], spec[key]):
        errors.append(f"{label} observed {json.dumps(record['observed'])}, "
                      f"required {key} {json.dumps(spec[key])}")
    return dict(**record, triggered=triggered, verdict=verdict)


INVALID = (OSError, ValueError, RuntimeError)


def _run_side(root, subject, side, payload, cases, report):
    errors = report["errors"]
    start = time.monotonic()
    try:
        batch = _batch(root, subject, payload)
    except subprocess.TimeoutExpired:
        errors.append(f"{side} timed out after {TIMEOUT}s")
        return
    except INVALID as exc:
        errors.append(f"{side} {exc}")
        return
    finally:
        report["seconds"][side] = time.monotonic() - start

    for case in CASES:
        try:
            evidence = _assess(case, side, cases[case], batch[case], errors)
            report["cases"][case][side] = evidence
        except INVALID as exc:
            errors.append(f"{side} {exc}")


def verify(experiment, before=None, after=None, *, pair=None):
    """Freeze one batch and check both sides against the same declaration."""
    errors = []
    rows = {}
    report = dict(ok=False, cases=rows, errors=errors, seconds={})
    try:
        root = directory(experiment)
        if pair is not None:
            if before is not None or after is not None:
                raise ValueError("use either pair or two directories")
            from .provenance import check_pair
            pair = directory(pair)
            before, after = pair / "before", pair / "after"
        subjects = {"before": directory(before), "after": directory(after)}
        data, identity = snapshot(root, subjects)
        report["sha256"] = identity
        if identity["before"] == identity["after"]:
            raise ValueError("before and after have identical subject content")
        if pair is not None:
            report["source"] = check_pair(root, pair, identity)
        doc = _contract(data)
        report["name"] = doc["name"]
        cases = doc["cases"]
        payload = json.dumps({c: cases[c]["input"] for c in CASES}).encode()
        for case in CASES:
            rows[case] = dict(required_order=cases[case]["required_order"])
        for side, subject in subjects.items():
            _run_side(root, subject, side, payload, cases, report)
            _, current = snapshot(root, subjects)
            if pair is not None and report["source"] != check_pair(root, pair, current):
                raise ValueError(f"preparation record changed during {side}")
            changed = [key for key in identity if current[key] != identity[key]]
            if changed:
                errors.append(f"changed during {side}: {', '.join(changed)}")
                break
    except INVALID as exc:
        errors.append(str(exc))
    report["ok"] = not errors
    return report
