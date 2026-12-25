# Building RunTwice

Once to reproduce. Twice to verify.

## Problem

A developer suspects a behavior is wrong. Which conditions matter? What is the cheapest experiment that still exercises them? Can the same input demonstrate the bug on the original code and show that the fix works? Today those steps often cost more than the edit. Optimize for time to a confirmed failure and time to a credible fix check. Count setup, iteration and human attention. Keep a small user-facing check for the impact the local experiment cannot establish.

## How to choose the experiment

Start at the nearest existing test boundary. An ordinary unit test may
suffice. Keep the implementation responsible for the decision and control
only the dependencies that make the question hard to answer. Derive the
expected effect from the product contract or an independent calculation.

- **Ordering.** [RaceKit](../examples/racekit/README.md) gates cooperating
  tasks at named events. Record cancellation completion after the call
  returns and read the public queue once both tasks finish. A requested
  schedule alone cannot establish that order.
- **Time.** [ModuleSim](../examples/modulesim/README.md) gives a C++ component
  a manual timer dependency. Deliver the stale callback and sample activity
  at the old and new deadlines. Keep the expected timeline outside the
  component. Serial callbacks leave real scheduling untested.
- **Data.** [LangBot](../examples/langbot/README.md) supplies a full-width
  separator to the public form conversion function and inspects the returned
  options. A separate UI check would establish whether users can select
  each color.

## What makes a fix check credible

Freeze the concrete inputs, necessary event order, specific original failure
and expected result before comparing two independently supplied subjects.
The driver observes events and effects. The verifier decides whether the
trigger occurred and compares the effects with the declaration. A different
failure on the original leaves the suspected bug unconfirmed.

Exercise normal behavior on both sides. Also arrange a probe that looks
correct while missing the trigger. This checks whether the experiment can
distinguish a fix from a run that never reached the decision. If a fix
removes the old path, the original probe stays inconclusive without its
trigger. Design a separate check for exclusion and continued progress under
the original business inputs.

Keep only the useful reproducer. The [local verifier](verify.md) accepts
experiment and subject directories directly. It assumes trusted, stationary
sources and honest observations. Its checks cover the supplied cases only.
Keep the workflow local and optional, without a service, global installation
or mandatory project configuration.

See the [roadmap](roadmap.md) for follow-up experiments.
