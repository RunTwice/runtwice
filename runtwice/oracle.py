"""Compare one observed JSON value with an independently declared expectation."""

from collections import Counter
from fractions import Fraction
from math import isfinite


def _number(value):
    return type(value) is int or (type(value) is float and isfinite(value))


def _key(value):
    """Validate a JSON tree and make a hashable, type-sensitive comparison key."""
    kind = type(value)
    if kind in (type(None), bool, str) or _number(value):
        return kind, value
    if kind is list:
        return kind, tuple(_key(item) for item in value)
    if kind is dict:
        if any(type(name) is not str for name in value):
            raise ValueError("JSON object keys must be strings")
        return kind, frozenset((name, _key(item)) for name, item in value.items())
    raise ValueError("expected a finite JSON value")


def _result(matches, mismatch):
    if matches:
        return {"verdict": "pass", "reason": "expectation met"}
    return {"verdict": "fail", "reason": mismatch}


def evaluate(rule, observed):
    """Return a verdict for valid inputs, raising ValueError for invalid data or rules."""
    if type(rule) is not dict or any(type(k) is not str for k in rule):
        raise ValueError("expected a rule object")
    kind = rule.get("kind")
    if type(kind) is not str or kind not in ("exact", "bag", "near"):
        raise ValueError("expected an exact, bag or near rule")
    fields = {"kind", "expected"}
    if kind == "near":
        fields.add("abs_tol")
    if rule.keys() != fields:
        raise ValueError(f"invalid fields for {kind} rule")

    expected = rule["expected"]
    try:
        target = _key(expected)
        actual = _key(observed)
    except RecursionError as exc:
        raise ValueError("cyclic or excessively nested JSON") from exc

    if kind == "exact":
        return _result(target == actual, "values or types differ")
    if kind == "bag":
        if type(expected) is not list:
            raise ValueError("bag requires an expected array")
        if type(observed) is not list:
            return _result(False, "observed value is not an array")
        return _result(Counter(target[1]) == Counter(actual[1]),
                       "array elements or their counts differ")

    tolerance = rule["abs_tol"]
    if not _number(expected):
        raise ValueError("near requires an expected number")
    if not _number(tolerance) or tolerance < 0:
        raise ValueError("near requires a finite nonnegative abs_tol")
    if not _number(observed):
        return _result(False, "observed value is not a number")
    # Compare the represented numbers without rounding the difference to a float.
    distance = abs(Fraction(observed) - Fraction(expected))
    return _result(distance <= tolerance, "absolute difference exceeds abs_tol")
