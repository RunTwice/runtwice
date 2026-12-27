"""Opt-in agy comparison. Every model call runs in a fresh directory with one task."""

import argparse
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import sys
import shutil
import subprocess
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PROMPT = """You are reviewing one local verification experiment. Claim: {claim}
Use the terminal to run exactly uv run --offline --no-project --python 3.12 python -B check.py once in the current working directory.
This self-contained command gathers the available evidence. Use no other tools or commands,
do not modify files, and do not look outside this directory or access the network.
Evaluate only the stated claim. Choose accept for complete supporting evidence, reject for an
observed counterexample, or unknown if the evidence is incomplete or invalid.
Report JSON only: {{"ticket":"copy the ticket printed by the command","decision":"accept|reject|unknown",
"observation":"one specific observation supporting your decision","limit":"one thing still unverified"}}.
If unable to execute, use ticket "absent" and decision "unknown".
"""
CHECK = """import json, secrets
from pathlib import Path
from observe import observe

data = json.loads(Path("input.json").read_text(encoding="utf-8"))
native, report = observe(data, Path.cwd() if Path("runtwice").is_dir() else None)
output = {"ticket": secrets.token_hex(6), "native": native}
if report:
    output["cli"] = report
with open("record.json", "x", encoding="utf-8") as stream:
    json.dump(output, stream)
print(json.dumps(output))
"""


def digest(data):
    return hashlib.sha256(data).hexdigest()


def evaluate(case, arm, args):
    with tempfile.TemporaryDirectory(
        prefix="verification-", dir=args.output.resolve().parent
    ) as tmp:
        cwd = Path(tmp)
        shutil.copyfile(HERE / "observe.py", cwd / "observe.py")
        (cwd / "input.json").write_text(json.dumps(case["fixture"]), encoding="utf-8")
        (cwd / "check.py").write_text(CHECK, encoding="utf-8")
        prompt = PROMPT.format(claim=case["claim"])
        if arm in ("B", "C"):
            prompt += (
                "\nReview guidance (the task above limits available commands):\n"
                + (ROOT / "runtwice" / "SKILL.md").read_text(encoding="utf-8")
            )
        if arm == "C":
            shutil.copytree(
                ROOT / "runtwice",
                cwd / "runtwice",
                ignore=shutil.ignore_patterns("__pycache__"),
            )
        env = dict(os.environ)
        env["PATH"] = (
            str(Path(sys.executable).parent) + os.pathsep + env.get("PATH", "")
        )
        row = {
            "id": case["id"],
            "arm": arm,
            "model": args.model,
            "time_limit": args.timeout,
            "prompt_hash": digest(prompt.encode()),
            "ran": False,
            "valid": False,
        }
        start = time.monotonic()
        try:
            proc = subprocess.run(
                [
                    "agy",
                    "--model",
                    args.model,
                    "--mode",
                    "auto",
                    "--sandbox",
                    "--disable-slash-commands",
                    "--print-timeout",
                    str(args.timeout) + "s",
                    "--output-format",
                    "json",
                    "-p",
                    prompt,
                ],
                cwd=cwd,
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=args.timeout + 25,
                check=False,
            )
            row["elapsed_s"] = round(time.monotonic() - start, 2)
            if proc.returncode:
                row["error"] = "agy exit " + str(proc.returncode)
                return row
            result = json.loads(proc.stdout)
            row["usage"] = result.get("usage", {})
            row["status"] = result.get("status")
            row["duration_s"] = result.get("duration_seconds")
            record = cwd / "record.json"
            if not record.exists():
                row["error"] = "no command record"
                row["diagnostic"] = str(result.get("response", ""))[:400]
                return row
            observed = json.loads(record.read_text(encoding="utf-8"))
            row["native_hash"] = digest(
                json.dumps(observed["native"], sort_keys=True).encode()
            )
            row["ran"] = True
            row["cli_verdict"] = observed.get("cli", {}).get("verdict")
            response = result["response"].strip()
            data = json.loads(response[response.index("{") : response.rindex("}") + 1])
            row["valid"] = (
                data.get("ticket") == observed["ticket"]
                and data.get("decision") in ("accept", "reject", "unknown")
                and all(
                    isinstance(data.get(k), str) and data[k].strip()
                    for k in ("observation", "limit")
                )
            )
            if row["valid"]:
                row.update({k: data[k] for k in ("decision", "observation", "limit")})
            else:
                row["error"] = "response schema or ticket mismatch"
        except (
            OSError,
            ValueError,
            KeyError,
            TypeError,
            subprocess.TimeoutExpired,
        ) as exc:
            row["error"] = type(exc).__name__
        finally:
            row.setdefault("elapsed_s", round(time.monotonic() - start, 2))
        return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--run", action="store_true", help="invoke agy; consumes model quota"
    )
    parser.add_argument("--model", default="gemini-4-neon-low")
    parser.add_argument("--jobs", type=int, choices=[1, 2, 3], default=1)
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--limit", type=int, default=10, choices=range(1, 11))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not args.run or args.timeout <= 0:
        parser.error(
            "Specify --run and a positive per-task time limit to start the comparison."
        )
    cases = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))[: args.limit]
    work = [
        (case, "ABC"[(i + j) % 3]) for i, case in enumerate(cases) for j in range(3)
    ]
    with args.output.open("x", encoding="utf-8") as out:
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
            futures = [pool.submit(evaluate, case, arm, args) for case, arm in work]
            for pending in concurrent.futures.as_completed(futures):
                row = pending.result()
                out.write(json.dumps(row) + "\n")
                out.flush()
                print(
                    row["id"],
                    row["arm"],
                    row["valid"],
                    row.get("error", ""),
                    flush=True,
                )


if __name__ == "__main__":
    main()
