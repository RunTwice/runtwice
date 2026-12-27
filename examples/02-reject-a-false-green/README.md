# Why did the audit reject 200 passing simulations?

A test can call the code under test without checking its answers. In this example, both JSON files say that all 200 seeds passed. The first records zero independent comparisons and zero injected faults.

## Compare the two receipts

From the repository root (`main` or `v0.3.0`), use Bash and Python 3.10+ (`python3`) on Linux or macOS. The script loads RunTwice directly from the checkout.

```sh
bash examples/02-reject-a-false-green/run.sh
```

| Recorded evidence | [First receipt](false_green_receipt.json) | [Second receipt](valid_receipt.json) |
| --- | ---: | ---: |
| Passing seeds | 200 | 200 |
| Calls to the system under test | 1,800 | 1,800 |
| Independent checks (`oracle_checks`) | 0 | 900 |
| Faults injected (`total_faults`) | 0 | 42 |
| Audit result | `false_green_rejected` | `pass` |
| Audit exit code | 2 | 0 |

Both audits use `--min-seeds 100 --require-faults`. The second also requires a hit at `net.drop`. Its receipt reports 30 such hits. The script checks both outcomes and prints `EXAMPLE_02_OK`.

## Audit one receipt directly

This command checks the second receipt. Expect `"verdict": "pass"`.

```sh
python3 -B -m runtwice audit examples/02-reject-a-false-green/valid_receipt.json \
  --min-seeds 100 --require-faults --require-fault-site net.drop --json
```

These are prepared fixtures. The script reads JSON files without running a Go simulation. For a real harness, confirm that the runner increments the counters only when a check executes or a fault fires.

[Example script](run.sh) · [Audit contract for v0.3.0](https://github.com/RunTwice/runtwice/blob/v0.3.0/docs/audit.md) · [Back to runtwice](../../README.md)
