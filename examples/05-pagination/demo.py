"""Replay eight fixed pagination predicates on a bounded set of SQLite catalogs."""

from contextlib import closing
from itertools import product
import sqlite3


# The SQL fixtures are fixed. The functions transcribe the pilot's Boolean model.
# i identifies a row, and (x, y) is the last displayed (priority, id).
CASES = {
    "J": ("p < :x OR (p = :x AND id > :y AND p > 0)", lambda p, i, x, y: p < x or (p == x and i > y and p > 0)),
    "K": ("(p <= :x AND id > :y) OR p < :x", lambda p, i, x, y: (p <= x and i > y) or p < x),
    "L": ("p < :x OR id > :y", lambda p, i, x, y: p < x or i > y),
    "M": ("p < :x OR (p = :x AND id > :y) OR :y < 1", lambda p, i, x, y: p < x or (p == x and i > y) or y < 1),
    "N": ("p <= :x AND id > :y", lambda p, i, x, y: p <= x and i > y),
    "P": ("p < :x OR (p = :x AND id >= :y)", lambda p, i, x, y: p < x or (p == x and i >= y)),
    "R": ("p < :x OR (p = :x AND id > :y)", lambda p, i, x, y: p < x or (p == x and i > y)),
    "V": ("p < :x OR (p = :x AND id > :y AND :y < 3)", lambda p, i, x, y: p < x or (p == x and i > y and y < 3)),
}
EXPECTED_FAILURES = {"J": 90, "K": 0, "L": 210, "M": 0, "N": 161, "P": 345, "R": 0, "V": 49}


def model(rows, size, eligible):
    remaining = rows
    ids = []
    for _ in range(len(rows) + 1):
        batch = remaining[:size]
        ids.extend(i for i, _ in batch)
        if len(batch) < size:
            break
        y, x = batch[-1]
        remaining = [(i, p) for i, p in rows if eligible(p, i, x, y)]
    return ids


def sqlite_pages(priorities, size, case):
    clause = CASES[case][0]
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE catalog (id INTEGER PRIMARY KEY, p INTEGER NOT NULL)")
        db.executemany("INSERT INTO catalog VALUES (?, ?)", enumerate(priorities, 1))
        args = {"size": size}
        pages = []
        for _ in range(len(priorities) + 1):
            where = f" WHERE ({clause})" if pages else ""
            query = "SELECT id, p FROM catalog" + where + " ORDER BY p DESC, id ASC LIMIT :size"
            batch = db.execute(query, args).fetchall()
            pages.append([i for i, _ in batch])
            if len(batch) < size:
                break
            args["y"], args["x"] = batch[-1]
        return pages


def main():
    # A fixed regression check plus a corrected filter and a no-cursor control.
    for case, size, expected in (("N", 1, [[2], []]), ("R", 1, [[2], [1], []]), ("N", 3, [[2, 1]])):
        pages = sqlite_pages([0, 1], size, case)
        print(f"{case} priorities=[0, 1] size={size} pages={pages}")
        if pages != expected:
            raise RuntimeError(f"Expected {expected}, got {pages}")

    failures = dict.fromkeys(CASES, 0)
    count = 0
    for n in range(1, 5):
        for priorities in product(range(3), repeat=n):
            rows = sorted(enumerate(priorities, 1), key=lambda row: (-row[1], row[0]))
            expected = [i for i, _ in rows]
            for size in (1, 2, 3):
                count += 1
                for case, (_, eligible) in CASES.items():
                    actual = [i for page in sqlite_pages(priorities, size, case) for i in page]
                    if actual != model(rows, size, eligible):
                        raise RuntimeError(f"Model disagrees with SQLite for {case}, {priorities}, size={size}")
                    failures[case] += actual != expected

    print(f"SQLite {sqlite3.sqlite_version}, {count} inputs per filter")
    print("Inputs violating the sorted-list rule:", failures)
    if count != 360 or failures != EXPECTED_FAILURES:
        raise RuntimeError("The bounded results differ from the pilot")
    print("EXAMPLE_05_OK")


if __name__ == "__main__":
    main()
