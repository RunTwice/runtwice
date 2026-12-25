# ModuleSim

From the checkout root with Python 3.10+ and a C++17 g++ compiler run the
paired experiment or the independent driver tests.

```sh
python3 -B -m runtwice verify examples/modulesim --before examples/modulesim/before --after examples/modulesim/after
python3 -B -m unittest -v tests.test_examples
```

Each subject supplies a complete `reservation.hpp`. The driver compiles
`driver.cpp` once with the supplied header in a temporary build, then starts
a fresh replay process per case. The original component expires on any
callback. The corrected one checks the callback deadline against the
current reservation deadline.

| Probe | Operations in absolute ticks | Expected activity |
| --- | --- | --- |
| target | Reserve until 10, renew at 6 until 20, fire at 10 and 20 | Active at 10 and 19, inactive at 20 |
| control | Reserve until 10, fire at 10 | Active at 9, inactive at 10 |
| missed | Follow target but drop the callback due at 10 | Same samples as target, missing callback evidence |

Edit the first `["advance", 6]` in the target input in `experiment.json` to
`["advance", 5]` to exercise an earlier renewal with the same requirements.
The manual clock stops at pending deadlines until a fire or drop. Timer
roles follow actual arm calls. A fire is recorded after the callback returns.
The target requires an accepted extension strictly before initial expiry.
Sample events identify public reads at a deadline or one tick before it.
Every sampled tick maps to the boolean returned by `active()`.

This example covers one reservation, at most one extension and serial delivery
at exact ticks. It cannot establish real scheduler timing or persistence.
In an application test, check that the renewed booking remains visible past
its old deadline and disappears at the new one.
