"""Model a lost reply, then replay each schedule against a real SQLite file."""

import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NamedTuple


class Observation(NamedTuple):
    trace: tuple[str, ...]
    reopened: tuple[int, int]  # stock and receipts before any retry
    final: tuple[int, int]


# Business rule for one request, independent of either transaction strategy.
EXPECTED = (1, 1)


def model(split):
    """Enumerate durable states after each step, allowing at most one disconnect."""
    initial = (2, 0)
    debited = (1, 0) if split else initial
    steps = ("lookup", "debit", "record", "commit")
    durable = (initial, debited, debited, (1, 1))
    yield None, Observation(steps, durable[-1], durable[-1])
    for index, point in enumerate(steps):
        stock, receipts = durable[index]
        prefix = steps[:index + 1] + ("disconnect",)
        if receipts:
            yield point, Observation(prefix + ("reuse",), durable[index], durable[index])
        else:
            yield point, Observation(prefix + steps, durable[index], (stock - 1, 1))


class Disconnect(Exception):
    """Stop this attempt and close its connection without sending a reply."""


def submit(db, split, interrupt_at, trace):
    def reached(point):
        trace.append(point)
        if point == interrupt_at:
            raise Disconnect

    db.execute("BEGIN")
    if db.execute("SELECT 1 FROM receipts WHERE request_id = 'order-7'").fetchone():
        trace.append("reuse")
        return
    reached("lookup")
    db.execute("UPDATE inventory SET stock = stock - 1")
    if split:
        db.execute("COMMIT")  # Bug: the debit is durable before the receipt exists.
    reached("debit")
    if split:
        db.execute("BEGIN")
    db.execute("INSERT INTO receipts VALUES ('order-7')")
    reached("record")
    db.execute("COMMIT")
    reached("commit")


def read_state(db):
    return db.execute("SELECT stock, (SELECT count(*) FROM receipts) FROM inventory").fetchone()


def replay(split, interrupt_at):
    trace = []
    with TemporaryDirectory() as directory:
        path = Path(directory) / "orders.db"
        with closing(sqlite3.connect(path, isolation_level=None)) as db:
            db.executescript("""
                CREATE TABLE inventory (stock INTEGER);
                INSERT INTO inventory VALUES (2);
                CREATE TABLE receipts (request_id TEXT PRIMARY KEY);
            """)
            try:
                submit(db, split, interrupt_at, trace)
            except Disconnect:
                trace.append("disconnect")
            else:
                if interrupt_at is not None:
                    raise RuntimeError(f"Requested interruption never reached: {interrupt_at}")

        with closing(sqlite3.connect(path, isolation_level=None)) as db:
            reopened = read_state(db)
            if interrupt_at is not None:
                submit(db, split, None, trace)
        # A new reader only sees work that the retry actually committed.
        with closing(sqlite3.connect(path)) as db:
            return Observation(tuple(trace), reopened, read_state(db))


def main():
    broken = dict(model(split=True))
    fixed = dict(model(split=False))
    failures = [point for point, result in broken.items() if result.final != EXPECTED]
    if not failures or any(result.final != EXPECTED for result in fixed.values()):
        raise RuntimeError("Expected a counterexample only for separate commits")
    shortest = min(failures, key=lambda point: len(broken[point].trace))
    print("One request starts with stock 2. Expected (stock, receipts) = (1, 1).")
    print("Shortest failing model trace:", " -> ".join(broken[shortest].trace))
    for split, cases in ((True, broken), (False, fixed)):
        for point, predicted in cases.items():
            actual = replay(split, point)
            if actual != predicted:
                raise RuntimeError(f"SQLite disagrees at {point}: {actual} vs {predicted}")
            if point == shortest:
                label = "Separate commits" if split else "One transaction"
                print(f"{label} in SQLite: reopened {actual.reopened}, after retry {actual.final}.")

    if shortest != "debit" or broken[shortest].final != (0, 1):
        raise RuntimeError("The expected double debit was not reproduced")
    for cases in (broken, fixed):
        if cases[None].final != EXPECTED or cases["commit"].final != EXPECTED:
            raise RuntimeError("A control failed")
    print("No interruption and lost reply after commit: both versions end at (1, 1).")
    print("EXAMPLE_04_OK")


if __name__ == "__main__":
    main()
