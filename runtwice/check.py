"""Check one recorded observation without running the subject."""

import json
import math
from pathlib import Path
import sys

from .oracle import evaluate


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key {ascii(key)}")
        result[key] = value
    return result


def _finite(token):
    number = float(token)
    if not math.isfinite(number):
        raise ValueError("numbers must be finite")
    return number


def _nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def _evaluate(record):
    required = {"basis", "rule", "observed"}
    if not isinstance(record, dict) or not required <= record.keys():
        raise ValueError("expected an object with basis, rule and observed")
    if record.keys() - required - {"required_order", "events"}:
        raise ValueError("unknown field in observation")
    if not _nonempty(record["basis"]):
        raise ValueError("basis must be a nonempty string")

    for key in ("required_order", "events"):
        values = record.get(key, [])
        if not isinstance(values, list) or not all(map(_nonempty, values)):
            raise ValueError(f"{key} must be an array of nonempty strings")
    order = record.get("required_order", [])
    if "required_order" in record and not order:
        raise ValueError("required_order cannot be empty")

    # Validate the rule even if the run missed the trigger.
    result = evaluate(record["rule"], record["observed"])
    remaining = iter(record.get("events", []))
    for event in order:
        if event not in remaining:
            return {"verdict": "inconclusive", "reason": f"missing event in order: {ascii(event)}"}
    return result


def check(source):
    """Read one UTF-8 JSON document from a path or standard input."""
    try:
        data = sys.stdin.buffer.read() if source == "-" else Path(source).read_bytes()
        record = json.loads(
            data.decode("utf-8"), object_pairs_hook=_unique_object,
            parse_float=_finite, parse_constant=_finite,
        )
        return _evaluate(record)
    except (OSError, ValueError, RecursionError) as error:
        return {"verdict": "invalid", "reason": str(error) or "invalid observation"}
