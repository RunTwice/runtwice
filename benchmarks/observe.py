"""Collect a native control and, optionally, a RunTwice report for one fixed case."""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
import tempfile
import time
from pathlib import Path

RULE = "total >= 100"
CHANGES = {
    "boundary": "total > 100",
    "cap": "100 <= total < 1000",
    "invalid": "total >=",
    "disconnect": "total > 100",
}
DEFAULT = {
    "executed_seeds": 5,
    "passed_seeds": 5,
    "failed_seeds": 0,
    "sut_calls": 25,
    "oracle_checks": 10,
    "total_faults": 2,
    "fault_sites": {"net.drop": 2},
    "sample_trace_hashes": {"1": "0xaa"},
}


def command(*args):
    parts = [sys.executable, "-B", *args]
    return subprocess.list2cmdline(parts) if os.name == "nt" else shlex.join(parts)


def tool(checkout, *args):
    proc = subprocess.run(
        [sys.executable, "-B", "-m", "runtwice", *map(str, args), "--json"],
        cwd=checkout,
        capture_output=True,
        text=True,
        timeout=35,
        check=False,
    )
    data = json.loads(proc.stdout)
    return {"exit": proc.returncode, **data}


def pricing(spec, folder, checkout):
    root = folder / "pricing"
    root.mkdir()
    original = (
        f"def price(total):\n    return total - total // 10 if {RULE} else total\n"
    )
    path = root / "pricing.py"
    path.write_text(original, encoding="utf-8")
    checks = {50: 50, 99: 99, 100: 90, 200: 180, 1000: 900}
    limited = spec.get("limited", False)
    preamble = ""
    if limited:
        preamble = "if price(100) != 90:\n    time.sleep(1.3)\n"
    if "disconnect" in spec["mutations"]:
        preamble = (
            'if price(100) != 90:\n    raise SystemExit("test worker disconnected")\n'
        )
    (root / "check_price.py").write_text(
        "import time, unittest\nfrom pricing import price\n"
        + preamble
        + "class PriceTest(unittest.TestCase):\n"
        + "".join(
            f"    def test_{x}(self): self.assertEqual(price({x}), {checks[x]})\n"
            for x in spec["inputs"]
        )
        + "unittest.main()\n",
        encoding="utf-8",
    )
    faults = [
        {"id": k, "file": "pricing.py", "find": RULE, "replace": CHANGES[k]}
        for k in spec["mutations"]
    ]
    native = {
        "rule": "10% off orders of at least 100",
        "inputs": spec["inputs"],
        "planned": len(faults),
        "observations": [],
    }
    start = time.monotonic()
    for variant in [None, *faults]:
        if limited and variant and time.monotonic() - start >= 0.95:
            native["stop"] = "budget exhausted"
            break
        path.write_text(
            original if not variant else original.replace(RULE, variant["replace"]),
            encoding="utf-8",
        )
        run = subprocess.run(
            [sys.executable, "-B", "check_price.py"],
            cwd=root,
            text=True,
            capture_output=True,
            check=False,
            timeout=10,
        )
        lines = [
            line.split(" in ")[0] if line.startswith("Ran ") else line.strip()
            for line in run.stderr.splitlines()
            if line.startswith(
                ("FAIL:", "AssertionError", "SyntaxError", "test worker", "Ran ", "OK")
            )
        ]
        native["observations"].append(
            {
                "change": variant["replace"] if variant else "original",
                "exit": run.returncode,
                "log": lines,
            }
        )
    path.write_text(original, encoding="utf-8")
    if limited and (len(native["observations"]) != 2 or "stop" not in native):
        raise RuntimeError("Native timing control failed.")
    if not checkout:
        return native, None
    source = folder / "faults.json"
    source.write_text(json.dumps(faults), encoding="utf-8")
    report = tool(
        checkout,
        "patches",
        source,
        "--root",
        root,
        "--test-cmd",
        command("check_price.py"),
        "--budget",
        "0.95" if limited else "15",
    )
    if limited and not (report.get("budget_stopped") and report.get("tested") == 1):
        raise RuntimeError("Budget control failed. Rerun on an idle host.")
    return native, report


def simulation(spec, folder, checkout):
    receipts = [{**DEFAULT, **override} for override in spec["runs"]]
    native = {"receipts": receipts}
    if not checkout:
        return native, None
    (folder / "runner.py").write_text(
        "from pathlib import Path\nimport os, json\n"
        "count = Path('count')\ni = int(count.read_text()) if count.exists() else 0\n"
        "count.write_text(str(i+1))\n"
        f"records = {receipts!r}\n"
        "Path(os.environ['RUNTWICE_DST_RECEIPT']).write_text(json.dumps(records[i]))\n",
        encoding="utf-8",
    )
    return native, tool(
        checkout,
        "audit",
        "--run",
        command("runner.py"),
        "--cwd",
        folder,
        "--determinism-check",
        "--require-fault-site",
        "net.drop",
        "--require-faults",
    )


def observe(spec, checkout=None):
    with tempfile.TemporaryDirectory(prefix="rt-case-") as name:
        run = simulation if "runs" in spec else pricing
        return run(spec, Path(name), checkout)
