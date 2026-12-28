# Property-Based & Stateful Model Testing

**Trigger**
- Code implements parsers, codecs, formatters, math, pagination, normalization, or multi-step stateful APIs where hand-picked examples miss edge interactions.

**Minimal real experiment**
- For a cart that gets a fixed discount of 10 when its total reaches 100, compare [1, 100] with [100, 1]. Both should cost 91. Also try [1, 99] and [99, 1]. Equal totals alone can hide two identical wrong answers, so check the documented price of 90.
- Translate the contract into a small generator and run randomized shrinking cases (empty, Unicode, boundary ints, NaN/Inf, duplicates, or command sequences like `put -> delete -> put -> get`).
- Pin the smallest shrunk counterexample as a deterministic regression test.

**Independent oracle**
- Check algebraic laws (round-trip `decode(encode(x)) == x`, idempotence, monotonicity, ordering) or compare against a tiny `dict`/`list` reference model—never mirror production logic.

**False-green & false-positive pitfalls**
- Over-constrained generators or aggressive precondition filters can run near-zero effective examples and pass vacuously.
- Exhausting random examples reports `no_violation_found` within the sample budget, not proof of absence.

**Ecosystem discovery**
- Check existing test dependencies first. Otherwise search package registries for `property-based testing <lang>` or `stateful model testing <lang>` with shrinking and seed replay support.
