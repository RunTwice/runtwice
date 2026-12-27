"""Score an existing agent_eval.py JSONL file offline. No models are called."""

import argparse
import json
import math
import statistics
from pathlib import Path

ARMS = "ABC"
DECISIONS = ("accept", "reject", "unknown")
CASES = Path(__file__).with_name("cases.json")


def text(value):
    return isinstance(value, str) and bool(value.strip())


def collect(path, cases):
    """Require exactly one row per case and arm, in any completion order."""
    slots = {(case["id"], arm) for case in cases for arm in ARMS}
    if len(slots) != len(cases) * len(ARMS):
        raise ValueError("duplicate case id in case list")
    rows = {}
    settings = set()
    with path.open(encoding="utf-8-sig") as stream:
        for line, raw in enumerate(stream, 1):
            try:
                row = json.loads(raw)
            except ValueError as exc:
                raise ValueError(f"line {line}: {exc}") from exc
            if not isinstance(row, dict):
                raise ValueError(f"line {line}: expected a JSON object")
            key = row.get("id"), row.get("arm")
            if not all(map(text, key)) or key not in slots:
                raise ValueError(f"line {line}: unexpected slot {key}")
            if key in rows:
                raise ValueError(f"line {line}: duplicate slot {key}")
            if not text(row.get("model")):
                raise ValueError(f"{key}: missing or invalid model")
            if type(row.get("time_limit")) is not int or row["time_limit"] <= 0:
                raise ValueError(f"{key}: missing or invalid time_limit")
            if any(type(row.get(k)) is not bool for k in ("ran", "valid")):
                raise ValueError(f"{key}: ran and valid must be booleans")
            settings.add((row["model"], row["time_limit"]))
            rows[key] = row
    missing = slots.difference(rows)
    if missing:
        raise ValueError(f"missing slots: {sorted(missing)}")
    if len(settings) != 1:
        raise ValueError(f"mixed model or time_limit: {sorted(settings)}")
    return rows, settings.pop()


def summarize(arm, cases, rows, issues):
    counts = dict.fromkeys(
        (
            "valid",
            "correct",
            "false_accept",
            "false_reject",
            "unknown",
            "missing_record",
            "model_errors",
            "invalid_response",
        ),
        0,
    )
    elapsed, tokens, decisions = [], [], {}
    for case in cases:
        key = case["id"], arm
        row = rows[key]
        missing = [k for k in ("status", "prompt_hash") if not text(row.get(k))]
        duration = row.get("elapsed_s")
        if (
            type(duration) is int or (type(duration) is float and math.isfinite(duration))
        ) and duration >= 0:
            elapsed.append(duration)
        else:
            missing.append("elapsed_s")
        usage = row.get("usage")
        total = usage.get("total_tokens") if isinstance(usage, dict) else None
        if type(total) is int and total >= 0:
            tokens.append(total)
        else:
            missing.append("usage.total_tokens")

        error = row.get("error")
        actual, expected = row.get("decision"), case["expected"]
        response_fields = []
        if row["valid"]:
            response_fields = [k for k in ("observation", "limit") if not text(row.get(k))]
            if actual not in DECISIONS:
                response_fields.append("decision")
            missing.extend(response_fields)
        if error == "no command record" or (
            not row["ran"] and not error and row.get("status") == "SUCCESS"
        ):
            counts["missing_record"] += 1
        elif not row["ran"] or row.get("status") not in ("SUCCESS", None):
            counts["model_errors"] += 1
        elif not row["valid"] or error or response_fields:
            counts["invalid_response"] += 1
        else:
            decisions[case["id"]] = actual
            counts["valid"] += 1
            counts["correct"] += actual == expected
            counts["false_accept"] += actual == "accept" and expected != "accept"
            counts["false_reject"] += actual == "reject" and expected == "accept"
            counts["unknown"] += actual == "unknown"
        if missing or error or not row["valid"] or not row["ran"] or row.get("status") != "SUCCESS":
            issues.append(
                {
                    "id": key[0],
                    "arm": arm,
                    "missing_or_invalid": missing,
                    "error": error,
                    "status": row.get("status"),
                    "valid": row["valid"],
                    "ran": row["ran"],
                }
            )

    return {
        "total": len(cases),
        **counts,
        "accuracy_valid": {"numerator": counts["correct"], "denominator": counts["valid"]},
        "accuracy_total": {"numerator": counts["correct"], "denominator": len(cases)},
        "median_elapsed_s": statistics.median(elapsed) if elapsed else None,
        "elapsed_rows": len(elapsed),
        # Use the provider's reported total once per attempt, including failed attempts.
        "reported_total_tokens": sum(tokens) if tokens else None,
        "token_rows": len(tokens),
    }, decisions


def score(path, case_file=CASES, limit=None):
    cases = json.loads(case_file.read_text(encoding="utf-8-sig"))
    if not isinstance(cases, list) or not cases or (limit is not None and not 1 <= limit <= len(cases)):
        raise ValueError("expected a nonempty case list and --limit within its size")
    cases = cases[:limit]
    for case in cases:
        if (
            not isinstance(case, dict)
            or not text(case.get("id"))
            or case.get("expected") not in DECISIONS
            or not text(case.get("outcome"))
        ):
            raise ValueError("each case needs id, expected decision and CLI outcome")
    rows, (model, time_limit) = collect(path, cases)
    issues, arms, decisions = [], {}, {}
    for arm in ARMS:
        arms[arm], decisions[arm] = summarize(arm, cases, rows, issues)
    comparisons = []
    for case in cases:
        key = case["id"]
        group = {arm: rows[key, arm] for arm in ARMS}
        hashes = {arm: row.get("native_hash") if row["ran"] else None for arm, row in group.items()}
        known = {arm: value for arm, value in hashes.items() if text(value)}
        drift = len(set(known.values())) > 1
        if drift or len(known) < len(ARMS):
            issues.append(
                {
                    "id": key,
                    "native_hash": hashes,
                    "mismatch": drift,
                    "missing_arms": [arm for arm in ARMS if arm not in known],
                }
            )
        cli = group["C"].get("cli_verdict") if group["C"]["ran"] else None
        if cli != case["outcome"]:
            issues.append({"id": key, "arm": "C", "cli_verdict": cli, "expected_outcome": case["outcome"]})
        comparisons.append(
            {
                "id": key,
                "expected": case["expected"],
                "decisions": {arm: decisions[arm].get(key) for arm in ARMS},
                "native_match": False if drift else (True if len(known) == len(ARMS) else None),
                "expected_outcome": case["outcome"],
                "cli_verdict": cli,
            }
        )
    return {
        "model": model,
        "time_limit": time_limit,
        "cases": len(cases),
        "slots": len(rows),
        "arms": arms,
        "native_matched": sum(c["native_match"] is True for c in comparisons),
        "cli_matched": sum(c["cli_verdict"] == c["expected_outcome"] for c in comparisons),
        "comparisons": comparisons,
        "issues": issues,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="JSONL written by agent_eval.py")
    parser.add_argument("--cases", type=Path, default=CASES, help="case list used by the experiment")
    parser.add_argument("--limit", type=int, help="require exactly the first N cases")
    args = parser.parse_args()
    try:
        report = score(args.input, args.cases, args.limit)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
