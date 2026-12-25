# APScheduler spring-forward wait (issue #1103, PR #1114)

A user reported a one-hour stall across spring forward. This experiment calls
the real blocking scheduler's `_process_jobs()` once per case, without starting
its loop, running jobs or sleeping. A temporary clock replaces the scheduler
module's datetime during that call. A fresh memory store reports no due jobs
and supplies one next activation. The driver checks the scheduler module path
and records clock reads, store queries, the offset relationship at the store
and the returned wait.

Both endpoints share one America/Los_Angeles ZoneInfo object. On March 8,
2026, 01:59:59 PST is 09:59:59 UTC and 03:00:00 PDT is 10:00:00 UTC.
Converting each endpoint to UTC gives one elapsed second. Subtraction with
the same local timezone counts the skipped hour too.

| Local interval | Computed wait before | Computed wait after | Coverage |
| --- | ---: | ---: | --- |
| 01:59:59 to 03:00:00 | 3601 s | 1 s | Offset increased |
| 01:59:58 to 01:59:59 | 1 s | 1 s | Normal control |
| 03:00:00 to 03:00:01 | 1 s | 1 s | Inconclusive on both sides, no offset increase |

## Offline reproduction

Run from the RunTwice root with Python 3.12, system IANA timezone data and
an absolute `DEPS` directory containing tzlocal 5.3.1. Set `PAIR` to the
absolute directory containing the supplied before and after exports. To
prepare a new pair instead, use a fresh output path outside RunTwice and
set `REPO` to a trusted local APScheduler Git root with both commits.

```sh
python3.12 -B -m runtwice.extract --repo "$REPO" --out "$PAIR" \
  --before 0636bf4931fddb706b948b6781ebbd76058f1443 \
  --after 1693db4d8861bf941d299d79a586797ad0ac6467 --path src/apscheduler
```

Each subject retains `src/apscheduler`. For the supplied layout,
set `DEPS="$PAIR/deps"`. Run the independent tests and paired check with

```sh
python3.12 -B -m unittest tests.test_gap -v
time PYTHONPATH="$DEPS" python3.12 -B -m runtwice verify examples/apscheduler \
  --before "$PAIR/before" --after "$PAIR/after" --json
```

The table records a successful paired run. Shell wall time was 0.450 s
including verifier startup and identity checks. The verifier timed the three
cases together at 0.158 s before and 0.146 s after. Source export and
dependency preparation were already complete and unmeasured. No compilation
was required. The returned waits describe a scheduling decision only.
Actual wakeup and job delivery during the reported incident remain untested.
No upstream test timing or speedup comparison was made.
