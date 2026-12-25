# RaceKit

From the checkout root with Python 3.10+ run the paired experiment or the
independent driver tests.

```sh
python3 -B -m runtwice verify examples/racekit --before examples/racekit/before --after examples/racekit/after
python3 -B -m unittest -v tests.test_examples
```

Each subject supplies its own complete `scheduler.py`. The driver injects
one transient send failure and reads the public `pending()` queue after both
tasks finish. The schedules and queue expectations live in `experiment.json`.

| Probe | Cancellation | Expected queue |
| --- | --- | --- |
| target | After retry decision, acknowledged before enqueue attempt | Empty |
| control | None | One retry for dentist-17 |
| missed | During send | Empty, with no retry attempt to test the fix |

The original scheduler appends even after cancellation during preparation.
The corrected scheduler checks cancellation again immediately before appending.
Both report entry to the enqueue attempt. The cancellation task marks
completion only after the call returns.

Use one `runtwice.order.EventOrder` per run. Call `mark(name)` once per
checkpoint and `await order.wait(name)` to gate another task. Signals stay
set. Use `order.saw(*names)` to check a nonempty ordered subsequence.
The driver cleans up both tasks. Its one-second checkpoint and three-second
run limits detect stalls.

Coverage is limited to cooperative tasks on one event loop and an in-memory
queue. In an application test, cancel during retry preparation and check that
no notification arrives at the scheduled retry time.
