# robfig/cron issue 206

Removing an unrelated job should leave the hourly job due at minute 60.
At minute 45 that leaves 15 minutes. Reusing the start time gives a fresh
60-minute wait instead, predicting a first callback at minute 105.

Use Python 3.10+, local Go 1.26.3 and two separately supplied production
package directories from github.com/robfig/cron. Set `BEFORE` to the export
of `e4fa405d9559d6421e845edf5997b89461e3fd71` and `AFTER` to the export of
`1cba5e61f90e9a2b025724c1291d300ef5ecf932`. From the repository root run

```sh
(
  set -e
  cache=$(mktemp -d)
  trap 'rm -r "$cache"' EXIT
  export GOCACHE="$cache"
  python3 -B -m unittest tests.test_cron -v
  python3 -B -m runtwice verify examples/cron --before "$BEFORE" --after "$AFTER" --json
)
```

The synthetic test exercises an ignored removal and a wrong callback. It
also warms the temporary Go cache. Cold standard library compilation can
approach the driver's 28-second wall limit. The verifier times each batch
including copying and compilation, excluding export preparation and any
prior cache warmup. Each batch copies unchanged production Go files into a
fresh Go 1.26 module and runs one Go test with a four-second test timeout.

Each probe starts a separate scheduler in a cooperative `testing/synctest`
clock. Public snapshots show the pending jobs and removal. After quiescence
the probe counts channel deliveries at minute 60 and collects callback
timestamps through minute 110, before the second job would be due.

| Probe | Two-hour job | Before | After |
| --- | --- | --- | --- |
| Target | Removed at 45 | 105, fail | 60, pass |
| Control | Retained | 60, pass | 60, pass |
| Missed | Removed at 0 | 60, inconclusive | 60, inconclusive |

These are first callback minutes observed on the supplied exports. Immediate
removal leaves no elapsed interval to expose stale time. The chosen periods
are simulated examples. This checks neither real scheduling latency nor
time saved over upstream tests, which may already use short intervals.

## Same-clock calibration

For a shorter comparison with real timers, keep the extracted `go.mod`.
Run `python3 -B examples/cron/compare_clocks.py --before "$BEFORE" --after "$AFTER"`.
It builds one test executable per subject and runs the pair concurrently in
virtual time. Pass `--wall` only if willing to wait about ten and a half
minutes. The opt-in check uses the same executables and enables modern Go
timer channels on both paths. Run an idle Linux host for the wall trial.

The first callback is due after six minutes and an unrelated job is removed
at 270 seconds. The original comes about 270 seconds late. The candidate
should run at the promised instant. The wall probe allows two seconds of
jitter and measures lateness relative to the public deadline, which rounds
to a whole second. This calibration uses shorter periods than the main
experiment. It tests one trace, without replacing the two validation controls.
