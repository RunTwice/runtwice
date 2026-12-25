# RunTwice owner review

## Round 3 results

The offline local suite passed 63 tests. See the [verified public cases and clock comparisons](round3-results.md) for six paired runs with pinned exports. Local tests exercise the tools and synthetic controls. They do not download public repositories or start the lengthy wall checks.

## Round 2 results

The local suite passed all 29 tests. Both synthetic pairs and the [real public parser](measurements.md) reproduced the declared failure on the original, passed on the candidate, passed the normal control and returned inconclusive for the intentionally missed trigger. Reversing the final cancellation events or removing the initial timer callback from the recorded driver output made the paired check fail even with the correct resulting value. The C++ renewal also reproduced at tick 5.

## Round 2 checklist

Run from the repository root with Python 3.10+. These are acceptance
criteria. Record actual results separately, including any skipped checks.

1. Run the Python smoke check. Expect exit 0, `ok=true`, empty `errors` and
   distinct subject hashes. Check the target event order on both sides and
   confirm the pending queue changes from one retry to empty.

   ```sh
   python3 -B -m runtwice verify examples/racekit --before examples/racekit/before --after examples/racekit/after --json
   ```

2. Check rejection of identical sources. Expect exit 1 and an identical
   subject content error before either batch runs.

   ```sh
   python3 -B -m runtwice verify examples/racekit --before examples/racekit/before --after examples/racekit/before --json
   ```

3. For a full local review, use C++17 `g++` and a temporary directory that
   permits execution. Run serially outside benchmarking. Expect the renewed
   reservation to be active at ticks 10 and 19 only on the corrected side
   of the target, and inactive at 20 on both. Require the suite to pass.

   ```sh
   python3 -B -m runtwice verify examples/modulesim --before examples/modulesim/before --after examples/modulesim/after --json
   python3 -B -m unittest discover -v
   ```

4. For each successful pair, inspect all six records against the
   [verification criteria](verify.md). Require the specific target failure
   then a pass, two passing controls and two untriggered, inconclusive missed
   probes with expected observations.
5. Treat the [public form comparison](../examples/langbot/README.md) as a
   separate check requiring prepared local sources and dependencies. Record
   it as unrun if unavailable. Synthetic tests cannot establish upstream results.

## Historical v0 observations

The following findings belong to the retired interface, checked with
Python 3.10.12 and g++ 11.2.0. They provide no round 2 measurements.

All 17 tests passed (7 RaceKit, 2 ModuleSim, 8 verifier). Each verification
ran six probes and exited 0. Both JSON reports had `ok=true` and no errors.
The 12 individual records showed the following results. Each trigger value
applies to both variants.

| Adapter | Case | Triggered | Before → after | Observed events and effects |
| --- | --- | --- | --- | --- |
| RaceKit | target | true | fail → pass | After transient failure, retry decision preceded cancellation completion, then enqueue attempt. Pending retries went from one dentist-17 to none. |
| RaceKit | control | true | pass → pass | Transient failure led to retry decision and enqueue attempt without cancellation. Both queued dentist-17 once. |
| RaceKit | missed | false | inconclusive → inconclusive | Cancellation completed before transient failure. Neither run reached retry decision or enqueue attempt. Both queues were empty. |
| ModuleSim | target | true | fail → pass | Renewed at 6 until 20. Both callbacks fired at 10 and 20. Activity at 10, 19, 20 changed from false/false/false to true/true/false. |
| ModuleSim | control | true | pass → pass | Without renewal both were active at 9 and inactive after the callback at 10. |
| ModuleSim | missed | false | inconclusive → inconclusive | Both dropped the callback at 10 and fired at 20. Activity was true/true/false at 10, 19, 20. |

Removing `10 fired 10` from a temporary ModuleSim target/after trace left
samples equal to expectations. Reassessment returned false for the trigger
and inconclusive for the verdict. The verifier rejected that target record.

Invalid arguments exited 2 with stderr and empty stdout. With g++ absent
from the subprocess search path, ModuleSim exited 1 and the JSON verifier
exited 1 with six errors.

That review covered one cooperative queue and one virtual timer schedule.
Real delivery, concurrent callbacks and independent revision builds were
outside its scope.
