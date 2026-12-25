# Multica PR 13339 — which 03:00 comes next?

For [multica-ai/multica#13339](https://github.com/multica-ai/multica/pull/13339),
the question is whether `NextOccurrenceAfterUTC` returns the first matching
instant strictly after its cursor. All probes use `*/15 3 * * *` in
`Pacific/Chatham`. The wildcard minute field allows both copies of a matching
wall time during a rollback.

On 2026-04-04 at 14:00 UTC, Chatham rolls back from UTC+13:45 to UTC+12:45.
At 14:10 UTC the local clock reads 02:55 on April 5 for the second time.
The driver converts the cursor to local time and checks whether subtracting
one elapsed hour gives the same local date and clock reading. It then calls
the real function and records its successful return, the timestamp and the
strict UTC comparison. The overlap evidence describes the input at the call
boundary. It cannot identify internal branches.

## Observations from the supplied snapshots

| Probe | Cursor UTC | Local 02:55 | Independent next UTC | Before | After |
| --- | --- | --- | --- | --- | --- |
| Target | Apr 4 14:10 | Second copy | Apr 4 14:15 | 13:15 fail | 14:15 pass |
| Control | Apr 5 14:10 | Ordinary day | Apr 5 14:15 | 14:15 pass | 14:15 pass |
| Missed | Apr 4 13:10 | First copy | Apr 4 13:15 | 13:15 inconclusive | 13:15 inconclusive |

The old target result is 55 minutes before the cursor. Both answers display
as 03:00 locally. The missed probe has the same wall time one hour *later*,
so even a correct answer leaves the target order uncovered.

The schema 2 manifest freezes the inputs and assertions. Run
`python3 -B -m unittest tests.test_calendar -v` from the repository root to
check them independently. The Python oracle advances through at most 15 UTC
minute boundaries, converting each with `zoneinfo` and testing for hour 3
and a minute divisible by 15. Exhaustion raises an error. This bound suits
these cursors only. The oracle covers this expression only and shares the
dependency on accurate time-zone data with Go.

## External fixture layout

Set `MULTICA_FIXTURES` to the directory containing these two immutable exports.
Use the supplied public source under its applicable license and additional
terms. Keep it outside this repository.

| Directory | Multica revision |
| --- | --- |
| `before/` | `2f56cf3bb45427d7c2c5d6d4b40a1d1d878066f3` |
| `after/` | `407964d7654a0440831cb4e663dec82dc55d037f` |

Use `runtwice.prepare` to keep the original path
`server/internal/service/cron.go` alongside the pinned dependency. The
older flat layout below is accepted too. Its root `cron.go` must be the
unchanged service file from that revision. The entire
`cronlib/` list comes from `github.com/robfig/cron/v3` v3.0.1.

```text
cron.go
cronlib/
    chain.go
    constantdelay.go
    cron.go
    doc.go
    go.mod
    logger.go
    option.go
    parser.go
    spec.go
```

## Recreate the full pair

Supply local clones containing the commits in [sources.json](sources.json).
Include the robfig/cron v3.0.1 tag. Choose a new output directory.

```sh
python3 -B -m runtwice.prepare examples/multica-calendar --repo "$MULTICA" \
  --dep "cronlib=$CRON" --out "$MULTICA_FIXTURES"
export GOCACHE="$(go env GOCACHE)"
python3 -B -m runtwice verify examples/multica-calendar --pair "$MULTICA_FIXTURES" --json
```

The trial links only the selected source file and its dependency into an
isolated module using Go 1.26.3. A full server build may require a different
toolchain. Check the [Multica License](https://github.com/multica-ai/multica/blob/main/LICENSE)
before use. No third-party source is included here.

## Offline verification

Use local Go 1.26.3, Python 3.10+, IANA zone data and a filesystem supporting
symlinks. From the repository root, prepare a temporary Go build cache for
standard packages so a cold compile is less likely to exceed the verifier's
30-second batch limit. Use the same temporary cache for both batches.

```sh
python3 -B - "$MULTICA_FIXTURES" <<'PY'
import os, tempfile, subprocess, time, sys
from pathlib import Path
lab = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    env = dict(os.environ, HOME=tmp, GOENV="off", GOFLAGS="", GOWORK="off", GOTOOLCHAIN="local",
               GOPROXY="off", GOSUMDB="off", GOTELEMETRY="off", CGO_ENABLED="0",
               GOMAXPROCS="1", GOCACHE=tmp + "/cache")
    start = time.monotonic()
    subprocess.run(["go", "build", "-p=1", "testing", "encoding/json", "time", "os"],
                   env=env, check=True, timeout=60)
    print("Standard library seconds", time.monotonic() - start, flush=True)
    subprocess.run([sys.executable, "-B", "-m", "runtwice", "verify", "examples/multica-calendar",
                    "--before", lab / "before", "--after", lab / "after", "--json"],
                   env=env, check=True, timeout=70)
PY
```

Each driver call links the unchanged service file and original Go test into
a temporary module with a local replacement for cronlib. It runs
`go test -count=1 -p=1 -vet=off -timeout=3s .` once, with a 28-second outer
limit including compilation. Each probe has its own cursor and result and
calls the function once. Without an explicit GOCACHE the driver uses a fresh
temporary cache per batch. A cold build timed out in an earlier attempt.

In one successful local run, standard package preparation took 15.81 s.
The CLI reported 6.22 s before and 0.60 s after, including remaining build
work, execution and output parsing. The second batch reused compiled
dependencies. Fixture export was already complete and was not timed.
These timings establish no speedup. The one-hour difference between
answers is calendar data. No clock wait or simulated elapsed time was
needed. The exports contain no upstream tests for comparison. This check
does not exercise dispatch or the UI. A separate product check could
confirm that preview and dispatch select the second 03:00 at this cursor.
