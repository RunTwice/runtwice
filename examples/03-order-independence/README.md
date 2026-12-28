# Can swapping two items change the price?

An order gets 10 off once when its total reaches 100. A checkout bug uses the first item's price to decide whether the order qualifies. Four examples pass, including a single item priced at exactly 100.

Run the [demo](demo.py) from the repository root with Python 3.10 or later. It uses only the standard library and works offline.

```sh
python examples/03-order-independence/demo.py
```

**One rule gives us a property to test.** Reordering the same items must leave the amount due unchanged. The demo pairs prices from `1, 99, 100, 101` and checks each pair in both orders until it finds a difference.

| Same items in two orders | Before the fix | Expected from the rule | After the fix |
| --- | --- | --- | --- |
| `[1, 100]` and `[100, 1]` | 101 and 91 | 101 − 10 = 91 | 91 and 91 |
| `[1, 99]` and `[99, 1]` | 100 and 100 | 100 − 10 = 90 | 90 and 90 |

Two items are enough to expose the order bug. The second row shows why we also check the amount against the rule. Both orders agree on the wrong price.

The demo prints `EXAMPLE_03_OK` and exits 0 only when it reproduces the mistakes and the revised function passes the checks. It uses positive whole-number prices and one fixed discount. It leaves larger carts, tax and combined offers untested.
