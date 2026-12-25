# What to build next

The primary measurement is elapsed time from a concrete question to a reproducible failure and a trustworthy fix check. Record one-time setup, repeat cost and any uncertainty separately. A faster run that never exercises the failure is a loss.

## Third prototype

Five additional [public fixes](round3-results.md) exercise cooperative scheduling, extracted modules, virtual clocks and calendar arithmetic. Next, measure experiment authoring effort and compare with already accelerated upstream tests.

## Second prototype

The [local verifier](verify.md) accepts independent subject directories.
RaceKit and ModuleSim include synthetic pairs. The
[LangBot form example](../examples/langbot/README.md) provides a driver and
a standalone comparison for separately supplied public sources. Its synthetic
tests establish only the wiring.

## Next experiments in priority order

1. Extend the [measured parser comparison](measurements.md) to a rendered workflow field. Check user-visible behavior and one-time setup cost.
2. Shrink concrete input sequences under a time budget, preserving both the trigger and the same observed discrepancy. Return the smallest confirmed case seen so far. Avoid accepting a timeout as a reduced reproduction.
3. Extract a small ordinary C++ target using its original build metadata. Record any substitutes and compare a sample through the full program. An excluded dependency may have changed the behavior.
4. Try one existing language-specific schedule explorer on a cooperating example. Compare against explicit event gates on setup, reproducibility and time to first failure. Keep the back end optional.
5. Only add more language adapters or formal-model import if a measured experiment benefits. No fabricated speedups, badges or adoption claims.

Possible tools to evaluate include Hypothesis for input generation, RapidCheck
for C++ shrinking, Frontrun for schedules, Go testing/synctest for virtual
time and Quint Connect for model-derived cases. Preserve concrete inputs and
event evidence even when a tool provides a seed.

## Publication checklist

Review all tracked and untracked material for provenance and privacy. Keep machine paths, account information, runtime logs, build outputs and unrelated project references out of the tree. Choose licensing deliberately before release. Publication and repository access settings remain owner decisions.
