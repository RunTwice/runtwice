# How can a passing test suite miss an off-by-one bug?

Both suites pass against the original discount function. Only one checks the exact amount at which the discount starts. Targeted mutation testing exposes the gap by rerunning each suite with the same one-character change.

## Reproduce with runtwice v0.3.0

From the repository root (`main` or `v0.3.0`), use Bash and Python 3.10+ (`python3`) on Linux or macOS. The script loads RunTwice directly from the checkout.

```sh
bash examples/01-catch-a-real-bug/run.sh
```

The script runs [this patch](faults.json) against [pricing.py](pricing.py). It changes `if total >= 100:` to `if total > 100:` in a temporary copy.

| Order | Correct total | Total with the bug | [Original suite](test_weak.py) | [Boundary suite](test_strong.py) |
| --- | --- | --- | --- | --- |
| 50 | 50 | 50 | Checked | — |
| 99 | 99 | 99 | — | Checked |
| **100** | **90** | **100** | — | **Caught** |
| 200 | 180 | 180 | Checked | Checked |

## What should the two results say?

1. `"survived": 1` and exit 1. Both original checks still pass, so the suite misses the regression.
2. `"killed": 1` and exit 0. The boundary assertion `self.assertEqual(apply_vip_discount(100), 90)` fails on the changed function. The wrapper script expects this outcome and prints `EXAMPLE_01_OK`.

## Run the boundary check directly

From the repository root, use the same test command as the script.

```sh
python3 -B -m runtwice patches examples/01-catch-a-real-bug/faults.json \
  --root examples/01-catch-a-real-bug \
  --test-cmd 'python3 -B -m unittest test_strong' --json
```

To adapt this to your project, start with a regression you have fixed. Change only the condition that caused it, verify that the original code passes and check which assertion fails after the change. Other mistakes may still go undetected.

[Example script](run.sh) · [Patch format for v0.3.0](https://github.com/RunTwice/runtwice/blob/v0.3.0/docs/patches.md) · [Back to runtwice](../../README.md)
