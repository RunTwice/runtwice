# Can one retry deduct stock twice?

Stock starts at 2. A customer submits one order for one item. Even if the reply is lost and the client retries with the same request ID, the final state must be **1 item and 1 receipt**.

Run the [demo](demo.py) from the repository root with Python 3.10+ and its standard `sqlite3` module. It works offline.

```sh
python examples/04-retry-after-commit/demo.py
python -m unittest tests.test_retry_example
```

The model tracks the stock and receipts visible after reopening the database. It considers an uninterrupted request and one disconnect after each of four steps. The shortest failing trace commits the debit separately, then loses the connection before writing the receipt. The retry sees no receipt and deducts another item.

| Disconnect after | Separate commits, final (stock, receipts) | One transaction, final (stock, receipts) |
| --- | --- | --- |
| No disconnect | (1, 1) | (1, 1) |
| Receipt lookup | (1, 1) | (1, 1) |
| Stock debit | **(0, 1)** | (1, 1) |
| Receipt insert, before commit | **(0, 1)** | (1, 1) |
| Final commit, before reply | (1, 1) | (1, 1) |

The demo replays each trace against a fresh SQLite file. It checks which steps ran, reopens the file to read the state before retrying, then reads the final state through another connection. The regression test also checks the shortest case directly against the business rule.

This finite model covers one client, one request, at most one connection close and one retry. Closing a connection rolls back uncommitted work. The example does not simulate a process crash, power loss, database engine failure or a production workload.
