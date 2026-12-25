"""Paired anti-noise performance comparison with randomized AB/BA interleaving."""

from __future__ import annotations

import math
import os
from pathlib import Path
import random
import signal
import statistics
import subprocess
import time

MIN_ROUNDS_BASIC = 6
MIN_ROUNDS_P95 = 20
BOOTSTRAP_SAMPLES = 2000


def _run_once(cmd: str, cwd: Path, timeout: float) -> tuple[bool, float, str]:
    start = time.perf_counter()
    proc = subprocess.Popen(
        cmd,
        shell=True,
        cwd=str(cwd),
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
        return False, (time.perf_counter() - start) * 1000.0, f"command timed out after {timeout}s"
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    if proc.returncode != 0:
        detail = (err or out or "").strip().splitlines()
        tail = detail[-1][:200] if detail else f"exit code {proc.returncode}"
        return False, elapsed_ms, f"exit {proc.returncode}: {tail}"
    return True, elapsed_ms, ""


def _percentile(values: list[float], p: float) -> float:
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    rank = (len(ordered) - 1) * p
    low = math.floor(rank)
    high = math.ceil(rank)
    if low == high:
        return ordered[low]
    weight = rank - low
    return ordered[low] * (1.0 - weight) + ordered[high] * weight


def _statistic(pairs: list[tuple[float, float]], metric: str) -> float:
    if metric == "median":
        rels = [((a - b) / b) * 100.0 for b, a in pairs]
        return statistics.median(rels)
    if metric == "mean":
        rels = [((a - b) / b) * 100.0 for b, a in pairs]
        return statistics.mean(rels)
    if metric == "p95":
        b_p95 = _percentile([b for b, _ in pairs], 0.95)
        a_p95 = _percentile([a for _, a in pairs], 0.95)
        return ((a_p95 - b_p95) / b_p95) * 100.0
    raise ValueError(f"unsupported metric {metric!r}")


def _bootstrap_ci(
    pairs: list[tuple[float, float]],
    metric: str,
    seed: int,
    resamples: int = BOOTSTRAP_SAMPLES,
) -> tuple[float, float]:
    rng = random.Random(seed)
    n = len(pairs)
    estimates = []
    for _ in range(resamples):
        sample = [pairs[rng.randrange(n)] for _ in range(n)]
        estimates.append(_statistic(sample, metric))
    estimates.sort()
    low_idx = max(0, int(0.025 * resamples))
    high_idx = min(resamples - 1, int(0.975 * resamples))
    return estimates[low_idx], estimates[high_idx]


def _resolve_targets(
    before: str | None,
    after: str | None,
    pair: str | None,
    cmd: str | None,
    cwd: str | os.PathLike,
) -> tuple[str, Path, str, Path]:
    base_cwd = Path(cwd).resolve()
    if pair:
        if before or after:
            raise ValueError("choose --pair or --before and --after, not both")
        if not cmd:
            raise ValueError("--pair requires --cmd")
        pair_root = Path(pair).resolve()
        b_dir = pair_root / "before"
        a_dir = pair_root / "after"
        if not b_dir.is_dir() or not a_dir.is_dir():
            raise ValueError(f"pair directory must contain before/ and after/: {pair_root}")
        return cmd, b_dir, cmd, a_dir

    if not before or not after:
        raise ValueError("provide --pair with --cmd, or both --before and --after")

    if cmd:
        b_dir = Path(before).resolve()
        a_dir = Path(after).resolve()
        if not b_dir.is_dir() or not a_dir.is_dir():
            raise ValueError("with --cmd, --before and --after must be existing directories")
        return cmd, b_dir, cmd, a_dir

    return before, base_cwd, after, base_cwd


def compare_commands(
    before: str | None = None,
    after: str | None = None,
    *,
    pair: str | None = None,
    cmd: str | None = None,
    cwd: str | os.PathLike = ".",
    rounds: int = 12,
    warmup: int = 2,
    budget_pct: float = 10.0,
    metric: str = "median",
    timeout: float = 30.0,
    seed: int = 20261225,
) -> dict:
    """Run randomized AB/BA paired timing trials and return a structured verdict."""
    try:
        if metric not in ("median", "mean", "p95"):
            raise ValueError("metric must be median, mean, or p95")
        if rounds < 1:
            raise ValueError("rounds must be >= 1")
        if warmup < 0:
            raise ValueError("warmup must be >= 0")
        if budget_pct < 0 or not math.isfinite(budget_pct):
            raise ValueError("budget_pct must be a finite number >= 0")
        if timeout <= 0 or not math.isfinite(timeout):
            raise ValueError("timeout must be > 0")
        before_cmd, before_cwd, after_cmd, after_cwd = _resolve_targets(before, after, pair, cmd, cwd)
    except ValueError as exc:
        return {"verdict": "invalid", "reason": str(exc)}

    rng = random.Random(seed)

    # Warmup pairs (uncounted)
    for w in range(warmup):
        order = "AB" if rng.random() < 0.5 else "BA"
        steps = (("before", before_cmd, before_cwd), ("after", after_cmd, after_cwd))
        if order == "BA":
            steps = (steps[1], steps[0])
        for side, command, workdir in steps:
            ok, _, err = _run_once(command, workdir, timeout)
            if not ok:
                return {
                    "verdict": "invalid",
                    "reason": f"warmup {w + 1} {side} failed: {err}",
                }

    # Measured randomized AB/BA pairs
    samples = []
    pairs: list[tuple[float, float]] = []
    for r in range(rounds):
        order = "AB" if rng.random() < 0.5 else "BA"
        if order == "AB":
            ok_b, b_ms, err_b = _run_once(before_cmd, before_cwd, timeout)
            if not ok_b:
                return {"verdict": "invalid", "reason": f"round {r + 1} before failed: {err_b}"}
            ok_a, a_ms, err_a = _run_once(after_cmd, after_cwd, timeout)
            if not ok_a:
                return {"verdict": "invalid", "reason": f"round {r + 1} after failed: {err_a}"}
        else:
            ok_a, a_ms, err_a = _run_once(after_cmd, after_cwd, timeout)
            if not ok_a:
                return {"verdict": "invalid", "reason": f"round {r + 1} after failed: {err_a}"}
            ok_b, b_ms, err_b = _run_once(before_cmd, before_cwd, timeout)
            if not ok_b:
                return {"verdict": "invalid", "reason": f"round {r + 1} before failed: {err_b}"}

        if b_ms <= 0:
            return {"verdict": "invalid", "reason": f"round {r + 1} before duration was non-positive"}
        rel_pct = ((a_ms - b_ms) / b_ms) * 100.0
        pairs.append((b_ms, a_ms))
        samples.append({
            "round": r + 1,
            "order": order,
            "before_ms": round(b_ms, 3),
            "after_ms": round(a_ms, 3),
            "rel_pct": round(rel_pct, 3),
        })

    before_vals = [b for b, _ in pairs]
    after_vals = [a for _, a in pairs]
    summary = {
        "before_median_ms": round(statistics.median(before_vals), 3),
        "after_median_ms": round(statistics.median(after_vals), 3),
        "before_mean_ms": round(statistics.mean(before_vals), 3),
        "after_mean_ms": round(statistics.mean(after_vals), 3),
        "before_p95_ms": round(_percentile(before_vals, 0.95), 3),
        "after_p95_ms": round(_percentile(after_vals, 0.95), 3),
    }

    point_pct = _statistic(pairs, metric)
    min_needed = MIN_ROUNDS_P95 if metric == "p95" else MIN_ROUNDS_BASIC
    if rounds < min_needed:
        return {
            "verdict": "inconclusive",
            "reason": f"insufficient paired rounds ({rounds} < {min_needed}) for {metric}",
            "metric": metric,
            "budget_pct": budget_pct,
            "rounds": rounds,
            "warmup": warmup,
            "seed": seed,
            "relative_change_pct": round(point_pct, 3),
            "ci95_pct": None,
            "summary": summary,
            "samples": samples,
        }

    ci_low, ci_high = _bootstrap_ci(pairs, metric, seed=seed ^ 0x5A5A5A)
    if ci_low > budget_pct:
        verdict = "regression"
        reason = f"95% CI [{ci_low:+.2f}%, {ci_high:+.2f}%] exceeds +{budget_pct:.2f}% budget"
    elif ci_high <= budget_pct:
        verdict = "within_budget"
        if ci_high < 0:
            reason = f"improved: 95% CI [{ci_low:+.2f}%, {ci_high:+.2f}%] is below 0% (budget +{budget_pct:.2f}%)"
        else:
            reason = f"95% CI [{ci_low:+.2f}%, {ci_high:+.2f}%] stays within +{budget_pct:.2f}% budget"
    else:
        verdict = "inconclusive"
        reason = f"95% CI [{ci_low:+.2f}%, {ci_high:+.2f}%] straddles +{budget_pct:.2f}% budget; collect more rounds or reduce noise"

    return {
        "verdict": verdict,
        "reason": reason,
        "metric": metric,
        "budget_pct": budget_pct,
        "rounds": rounds,
        "warmup": warmup,
        "seed": seed,
        "relative_change_pct": round(point_pct, 3),
        "ci95_pct": [round(ci_low, 3), round(ci_high, 3)],
        "summary": summary,
        "samples": samples,
    }
