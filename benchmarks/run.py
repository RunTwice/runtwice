"""Run the offline ten-case benchmark and save native observations and CLI outputs."""

import json
from pathlib import Path

from observe import observe

HERE = Path(__file__).resolve().parent
EXITS = {
    "pass": 0,
    "fail": 1,
    "nondeterministic": 1,
    "inconclusive": 2,
    "false_green_rejected": 2,
}


def main():
    cases = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
    failures = []
    for case in cases:
        native, report = observe(case["fixture"], HERE.parent)
        outcome = case["outcome"]
        ok = (report["verdict"], report["exit"]) == (outcome, EXITS[outcome])
        if "runs" in case["fixture"]:
            ok &= report.get("determinism_verified") == (outcome == "pass")
            ok &= report.get("second_audit", {}).get("receipt") == native["receipts"][1]
            ok &= report.get("receipt") == native["receipts"][0]
        else:
            ok &= report["tested"] == len(native["observations"]) - 1
            ok &= report["total_patches"] == native["planned"]
        if not ok:
            failures.append(case["id"])
        print(
            json.dumps({"id": case["id"], "ok": ok, "native": native, "report": report})
        )
    if failures:
        raise SystemExit(f"Unexpected results: {failures}")


if __name__ == "__main__":
    main()
