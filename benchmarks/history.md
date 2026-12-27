# Two checks of RunTwice patch verdicts

Real CLI runs on Windows, CPython 3.12.16. Each starts with `VALUE = 1` and a passing test. The tables preserve the reported verdict, process exit code and relevant JSON fields. These are regression cases for the verifier. No agent took part.

## A. Does a syntax error count as a detected regression?

Replace `VALUE = 1` with `VALUE = (`. Importing the module stops at `SyntaxError: '(' was never closed` before the assertion can run.

| Commit | verdict | exit | killed | results[0].outcome |
| --- | --- | ---: | ---: | --- |
| [42d3e63](https://github.com/RunTwice/runtwice/commit/42d3e6313e819456089acb4cfe1609a5d717848c) | pass | 0 | 1 | killed |
| [f2b8316](https://github.com/RunTwice/runtwice/commit/f2b8316d16d22dcc6be26257ffe60b73690b6df5) | inconclusive | 2 | 0 | compile_error |

## B. What if the budget runs out after one detected change?

The test rejects 2 and accepts 3. A 1.3 s delay on 2 exhausts the short budget before 3 is tried. The longer control confirms a surviving patch on both versions.

| Revision | budget (s) | verdict | exit | tested | killed | survived | budget_stopped |
| --- | ---: | --- | ---: | ---: | ---: | ---: | --- |
| [a677715](https://github.com/RunTwice/runtwice/commit/a677715c077a5cf1d09b2831b8d9c4b80e34c374) | 0.95 | pass | 0 | 1/2 | 1 | 0 | true |
| v0.3.0 candidate | 0.95 | inconclusive | 2 | 1/2 | 1 | 0 | true |
| a677715 | 15 | fail | 1 | 2/2 | 1 | 1 | false |
| v0.3.0 candidate | 15 | fail | 1 | 2/2 | 1 | 1 | false |

The short candidate run reported `"untested_ids": ["missed"]`. The candidate run used the 0.3.0 development tree based on a677715.

## Reproduce

From the candidate checkout with full Git history, save this block as `repro.py` and run `python -B repro.py` with Python 3.10+. Inspect the JSON for each run. For B, compare the short runs only when both say `tested=1`, `killed=1`, `timeout=0` and `budget_stopped=true`.

```python
from pathlib import Path
import io, json, os, shlex, subprocess, sys, tempfile, zipfile

def invoke(repo, args, checks, runner, **flags):
    parts = [sys.executable, "-B", runner]
    cmd = subprocess.list2cmdline(parts) if os.name == "nt" else shlex.join(parts)
    opts = [s for k, v in flags.items() for s in ("--" + k, str(v))]
    proc = subprocess.run([sys.executable, "-B", "-m", "runtwice", *args, "-",
                           "--root", str(src), "--test-cmd", cmd, *opts, "--json"],
                          cwd=repo, input=json.dumps(checks), capture_output=True, text=True)
    if not proc.stdout:
        raise RuntimeError(proc.stderr)
    print(repo.name, runner, flags, proc.returncode, proc.stdout.strip())

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    for ref in ("42d3e63", "f2b8316", "a677715"):
        archive = subprocess.check_output(["git", "archive", "--format=zip", ref, "runtwice"])
        zipfile.ZipFile(io.BytesIO(archive)).extractall(tmp / ref)
    src = tmp / "fixture"
    src.mkdir()
    (src / "app.py").write_text("VALUE = 1\n")
    (src / "test_a.py").write_text("import app\nassert app.VALUE == 1\n")
    bad = [dict(id="syntax", file="app.py", find="VALUE = 1", replace="VALUE = (")]
    for ref in ("42d3e63", "f2b8316"):
        invoke(tmp / ref, ["run", "patches"], bad, "test_a.py")

    (src / "test_b.py").write_text(
        "import app, time\nif app.VALUE == 2:\n    time.sleep(1.3)\nassert app.VALUE != 2\n")
    batch = [dict(id=k, file="app.py", find="VALUE = 1", replace=f"VALUE = {v}")
             for k, v in (("detected", 2), ("missed", 3))]
    for repo in (tmp / "a677715", Path.cwd()):
        for budget in (0.95, 15):
            invoke(repo, ["patches"], batch, "test_b.py", budget=budget)
```
