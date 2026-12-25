# A retry beyond the time budget

[Issue 200](https://github.com/cenkalti/backoff/issues/200) and
[the fix](https://github.com/cenkalti/backoff/pull/201) concern time consumed
by a notification callback. The library considers a new wait before invoking
the callback. What if the callback consumes the remaining allowance?

The experiment uses the public package's 15-minute default. It supplies an
operation that fails after 890 seconds and would succeed on a second attempt.
At that point a five-second delay fits. Notification takes six seconds.
A new attempt would now start at 901 seconds. The original reports success
after two attempts. The corrected code returns a budget error at 896 seconds
and preserves the operation's error. The target is a deliberately long
variant of an issue that also has a small upstream reproducer.

The normal case leaves ample time to retry. In the missed case the first
operation already consumed 899 seconds. The five-second delay never fits,
so no notification runs. Both revisions return a budget error without
testing the decision after notification.

## Reproduce

Use a local clone of `https://github.com/cenkalti/backoff` containing the
two commits pinned in `sources.json`, Python 3.10+ and Go 1.26.3. Set
`REPO` to the clone and `PAIR` to a fresh path outside both checkouts.
No additional Go modules are needed.

```sh
python3 -B -m runtwice.prepare examples/backoff --repo "$REPO" --out "$PAIR"
python3 -B -m runtwice verify examples/backoff --before "$PAIR/before" --after "$PAIR/after" --json
python3 -B examples/backoff/compare_clocks.py --before "$PAIR/before" --after "$PAIR/after"
```

The verifier runs all three probes with a separate Go testing/synctest
clock for each. It builds one temporary test binary per revision. The
last command separately measures building and then replaying just the
target with the two binaries in parallel. To observe the same target on
real clocks, explicitly append `--wall` to the last command. It waits
about 15 minutes with both versions running concurrently and compares
events and results against the virtual runs. No external calls are made.
The operation and callback delays are synthetic. This checks budget
accounting, not the duration of a real external request.
