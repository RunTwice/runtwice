# Check one observation

Run `python3 -m runtwice check FILE_OR_DASH [--json]` from the project root.
Use a file path or `-` for standard input. The command reads one UTF-8 JSON
object into memory. It never executes the supplied file.

Suppose a draft editor promises that a second save replaces the first.
This synthetic example should pass. Remove either `saved` event and the
same text becomes inconclusive.

```sh
python3 -m runtwice check - --json <<'JSON'
{
  "basis": "Draft contract v1 says reopening shows the last completed save",
  "rule": {"kind": "exact", "expected": "blue"},
  "observed": "blue",
  "required_order": ["saved", "saved", "reopened"],
  "events": ["saved", "edited", "saved", "reopened"]
}
JSON
```

## Record format

Supply a nonblank `basis` naming the contract or independent calculation,
one `rule`, and the actual `observed` JSON value. Explicit `null` is a value.
Missing fields, extra fields, duplicate keys at any depth and nonfinite
numbers are invalid. Use small records within Python's JSON parser limits.

| Example rule | Expectation |
| --- | --- |
| `{"kind":"exact","expected":0}` | Equal JSON values with matching types, including nested values |
| `{"kind":"bag","expected":[2,1,1]}` | Array in any order with matching types and duplicate counts |
| `{"kind":"near","expected":2,"abs_tol":0.1}` | Number within the nonnegative absolute tolerance, including the boundary |

Booleans are distinct from numbers. A valid bag or near rule fails on
an observation of the wrong type.

Both event fields are optional arrays of nonblank strings. If supplied,
`required_order` must contain at least one event. Each name must occur
in `events` after the preceding match. Extra events are allowed and
each repeat needs a separate occurrence. Omitted `events` means an empty
trace. Omit `required_order` when the check has no ordering condition.

## Interpret the result

The default output is a verdict followed by a reason. `--json` returns an
object with string fields `verdict` and `reason`.

| Verdict | Exit | Meaning |
| --- | --- | --- |
| pass | 0 | The trigger, if required, occurred and the observation matched |
| fail | 1 | The trigger, if required, occurred and the observation differed |
| inconclusive | 2 | The required order was missing, regardless of the observed value |
| invalid | 2 | The file was unreadable or the record was malformed, including a bad rule even when the trigger was missing |

## Collect evidence

Choose the inputs and write the expectation from the contract before
running the subject. For the draft example, save “red”, then “blue”.
Record each completion after the save returns successfully. Reopen the
same draft and capture the returned text directly. Keep the actual trace
and value together for that run. A planned schedule cannot establish
completion order. Check the visible editor separately if display matters.

The command trusts the supplied basis and observations. One passing run
cannot show that an earlier version exhibited the suspected failure or
that a change repaired it. For a repair claim use `python3 -m runtwice verify`
with a [paired experiment](verify.md). Keep inputs, trigger and expectation
fixed, confirm the specific failure before the change and check the result
afterward. A missing trigger leaves that question open.
