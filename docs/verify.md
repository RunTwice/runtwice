# Verify a local experiment

Run from the repository root with Python 3.10 or later. Supply three existing
directories. Omit `--json` for a text report.

```sh
python3 -B -m runtwice verify EXPERIMENT_DIRECTORY --before SUBJECT_A --after SUBJECT_B --json
```

For an experiment with [pinned sources](prepare.md) run
`python3 -B -m runtwice verify EXPERIMENT_DIRECTORY --pair PAIR --json`.
Use this instead of explicit before and after arguments. The verifier
checks recorded revisions, path selections, fixed dependency revisions and
the content of both exported trees before each side. It also checks that
the manifest and receipt stay unchanged. The report includes the revision
IDs and receipt fingerprints under `source`. Keep the original receipt
trusted. This offline check does not authenticate an upstream repository
or reconstruct a modified receipt.

Only run trusted local code. The [round 2 contract](round2.md) defines
`experiment.json` and `driver.py`. For each subject, before then after, the
verifier runs the current interpreter with `-B`, the absolute driver path,
`--subject` and the absolute subject path, from the experiment directory.
Both calls receive identical UTF-8 JSON on stdin containing just the three
case inputs keyed by name. Each driver call should build at most once, isolate
each case, clean up and exit zero on completion, including a business failure.

Stdout must contain one UTF-8 JSON object with exactly the three case keys.
Each record contains only `events` and `observed`. Events and required orders
are nonempty lists of distinct, nonblank strings. The verifier scans the
reported events from left to right for the required names in order, skipping
unrelated events. A missing or misplaced event makes coverage inconclusive.

| Case | Required order | Before observation | After observation |
| --- | --- | --- | --- |
| target | Present on both | Exact declared failure | Expected |
| control | Present on both | Expected | Expected |
| missed | Target order absent on both | Expected | Expected |

A covered case passes when its observation equals its expectation and fails
otherwise. An overall successful verification requires a **failed** before
target with the specific declared result, distinct from the expectation.
Both missed probes must look correct while remaining inconclusive.

Input, expected, target failure and observed values are nonempty objects.
Comparison includes all fields, ignores object key order, preserves array
order and distinguishes `true`, `1` and `1.0`. Floats use Python precision.
Duplicate JSON keys and non-finite numbers are invalid.

## Reading the report

Exit 0 means verification succeeded. Exit 1 means verification or execution
failed. Both write the report to stdout. Usage errors exit 2 with diagnostics
on stderr.

Check `ok` and `errors` first. In JSON, each entry such as `cases.target`
holds `required_order` and, for valid records, `before` and `after` with raw
`events` and `observed` alongside derived `triggered` and `verdict`.
Missing records indicate unavailable evidence. The verifier reports the
first unmatched required event and gives actual and required values for
mismatches. `seconds` records elapsed time per attempted batch including
output parsing. Timings do not affect verdicts.

## Identity and limits

`sha256` holds raw file hashes for `manifest` and `driver`, plus `before` and
`after` tree hashes. Tree hashes cover sorted recursive relative file paths
and length-delimited contents. They ignore timestamps, permissions and empty
directories. Equal trees fail verification. The verifier also fingerprints adjacent
`driver.*` support files (such as `driver.cpp`) and the verifier package's
top-level Python sources, up to 16 MiB per group. Other dependencies and
toolchains are outside that check. The verifier rechecks all recorded
identities after each batch and stops on changes.

Keep source outside excluded paths. The scanner skips `.git` and directories
named `__pycache__`, `.pytest_cache`, `.mypy_cache`, `.ruff_cache`, `CMakeFiles`,
`build` or `.build`. It rejects symbolic links and special files encountered
in the scan. Each tree allows 4,096 entries and 16 MiB of included file
contents. The manifest and driver each allow 16 MiB.

The direct driver call has a 30-second timeout and captures output in memory.
Use small outputs and stationary trees. Drivers run with caller permissions.
Snapshots cannot detect changes restored between checks or authenticate
code, inputs actually used, dependencies or events. Review the oracle and
driver independently. Coverage applies only to the supplied probes.

## Synthetic tests

```sh
python3 -B -m unittest discover -s tests -p test_verifier.py -v
```

These tests run the CLI against temporary source trees and fixture drivers.
