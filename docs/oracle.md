# Comparing an observed value

`runtwice.oracle.evaluate(rule, observed)` returns a dictionary with a
`verdict` of `"pass"` or `"fail"` and a short `reason` string. Branch on
the verdict. Reason wording may change.

| Complete example rule | What passes |
| --- | --- |
| `{"kind":"exact","expected":[1,true]}` | Same values and types recursively. Array order matters. Object key order is immaterial. |
| `{"kind":"bag","expected":[1,1,2]}` | Any permutation of the outer array. Counts matter and each element uses exact comparison. |
| `{"kind":"near","expected":5,"abs_tol":0.25}` | A number from 4.75 through 5.25 inclusive. Zero tolerance is valid. |

Pass decoded JSON using plain Python dictionaries with string keys, lists,
strings, integers, finite floats, booleans and `None`. Exact comparison
distinguishes `True`, `1` and `1.0`. Near accepts integers and floats
interchangeably and excludes booleans. A valid JSON observation of the wrong
type fails. Invalid data on either side, unknown rules, missing or extra
fields and invalid expectations or tolerances raise `ValueError`.

## Keep the expectation independent

Suppose a shop charges 125 cents per ticket and takes 50 cents off the
whole order when a coupon is accepted. For three tickets, calculate
375 minus 50 by hand. Freeze the inputs and the expected 325 cents before
running either version. Keep the rule outside the checkout code. Calling
its discount helper to compute the expectation could repeat the same bug.

```python
from runtwice.oracle import evaluate

rule = {"kind": "exact", "expected": 325}

def check_receipt(receipt):
    if receipt.get("coupon_accepted") is not True:
        raise RuntimeError("inconclusive trial, coupon acceptance unconfirmed")
    return evaluate(rule, receipt["total_cents"])
```

Supply the public receipt from each run. As a synthetic control, a receipt
with a total of 325 and no acceptance event must remain inconclusive.
Confirm the specific original failure separately. A different wrong total
also fails the rule.

## Limits

The oracle checks one value. It cannot establish which code ran or whether
the observation was honest. It builds comparison keys in memory for small
JSON trees. Cycles and excessive nesting are unsupported. Near compares
the exact values of the supplied numbers with absolute tolerance only.
Decimal text may already have rounded during float conversion. Use integer
minor units for exact money checks.
