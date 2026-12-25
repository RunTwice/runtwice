# RunTwice second prototype

Once to reproduce. Twice to verify.

## Goals

Separate the examples. Make one small, generic, trusted-local experiment interface. Run the same driver and checks against two independently supplied subject directories. The verifier derives trigger coverage from ordered event evidence and evaluates independent expectations. Never trust a verdict or trigger flag emitted by a program. Remain offline, lightweight, and honest about what cannot be checked.

## Interface shared by all contributors

From the root run

    python3 -B -m runtwice verify EXPERIMENT_DIRECTORY --before SUBJECT_A --after SUBJECT_B [--json]

Illustration

    python3 -B -m runtwice verify examples/racekit --before examples/racekit/before --after examples/racekit/after
An experiment is a directory with experiment.json and driver.py. Subjects are two existing directories, not variant labels. Always pass both paths explicitly. A subject can be a small independent source tree. Keep each example's complete original and corrected subjects in its before/ and after/ directories. A driver must not branch on revision name, path or a fix flag. Use real observed events. Never run a driver you do not trust.

The fixed UTF-8 experiment.json format (illustrative)

```json
{
  "schema": 2, "name": "example",
  "cases": {
    "target": {"input": {"x":1}, "required_order":["start","done"], "expected":{"y":2}, "failure":{"y":3}},
    "control": {"input":{"x":2}, "required_order":["start","done"], "expected":{"y":4}},
    "missed": {"input":{"x":1,"skip":true}, "required_order":["start","done"], "expected":{"y":2}}
  }
}
```

The three keys are mandatory for this prototype. Each input, expected, target failure and observed is a nonempty JSON object. For missed use the SAME required_order as target. The missed case intentionally omits or reorders a necessary event. No wildcard matches or regex. Use distinct event names. Extra irrelevant observations may be present.

Per subject run the current Python interpreter with -B ABSOLUTE_DRIVER_PATH --subject ABSOLUTE_SUBJECT_DIRECTORY, cwd the experiment directory. Send ONE JSON object via stdin with exactly the input objects, keyed by case, e.g. {"target":{"x":1},"control":{"x":2},"missed":{"x":1,"skip":true}}. Do not send expected results to the program. Stdout is ONE UTF-8 JSON object keyed by case. Per case send exactly {"events":["start","done"],"observed":{"y":2}}. No summary or verdict in driver output. Exit 0 for completed experiments even when a business expectation failed; nonzero for infra errors. Each batch builds at most once per subject, with isolated state per case. Clean up temporary builds.

The verifier must compute ordered-subsequence evidence from the fixed experiment contract for each case. Missing order yields inconclusive. Require target before to match the specific failure, after to match expected; both control probes must pass, both missed probes must be inconclusive and their apparent results should match expected (false-green controls). Check the original declaration target failure differs from expected. Reject malformed outputs, changed inputs, missing evidence, non-finite and duplicate JSON keys, stale equal subjects or invalid paths. Use strict typed JSON comparison. A valid experiment exits 0, failures 1, usage 2. JSON summary includes ok, cases, errors; show actual observations and per-side trigger status, minimal identity and timings. Output shape beyond these keys belongs to the verifier author. Never claim arbitrary program authentication or exhaustive testing.

## Scope

Preserve v0's worthwhile behavior. A breaking CLI for this private prototype is fine. Tests must run with python3 -B -m unittest discover -v. No repository commits, publication, dependency installs, uncontrolled processes or external access. Originals only, synthetic fixtures or a separately selected public example. No third-party source vendoring. Have a short, runnable example with a normal control and a missed probe. Reduce unnecessary repeated compilation without persisting binaries in the project.
