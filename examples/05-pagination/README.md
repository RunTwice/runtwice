# Can a cursor skip the next item?

Use Python 3.10+ with its standard `sqlite3` module. Run from the repository root, offline.

```sh
python examples/05-pagination/demo.py
```

The catalog sorts by descending priority and then ascending ID. Give row 1 priority 0 and row 2 priority 1. At page size 1 the result should be `[2]`, then `[1]`, then an empty page.

- **N** requires both `p <= :x` and `id > :y`. After row 2 the next ID is smaller, so the second page is empty.
- **R** accepts all lower priorities, applying the ID comparison only to equal priorities. It returns both rows in order.
- **Control** uses N with page size 3. The first page contains both rows, so the continuation filter never runs.

## What the replay checks

[The script](demo.py) compares eight hand-written SQL filters with a Python transcription of the Boolean conditions from the [original pilot](https://github.com/RunTwice/runtwice/issues/12). Each combination gets a fresh in-memory SQLite database. The independent expectation is the entire sorted sequence of IDs, each exactly once. Fetching stops on a short page or after `n + 1` requests to bound repeating cursors.

| Filter | J | K | L | M | N | P | R | V |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Failing inputs out of 360 | 90 | 0 | 210 | 0 | 161 | 345 | 0 | 49 |

`EXAMPLE_05_OK` means the three controls above matched, all 2,880 model and SQLite ID sequences agreed and the failure counts matched the recorded values. The script makes no model calls. It replays the database checks using fixed expressions. It cannot reproduce how Gemini chose its examples.

The bound is 1–4 static rows, IDs 1 through n, integer priorities 0–2 and page sizes 1–3. Larger catalogs, changing data and other database engines need separate checks. [Read the case study](https://runtwice.github.io/runtwice/sqlite-pagination/).
