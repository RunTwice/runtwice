# Property-Based & Stateful Model Testing

**Trigger**
- Code implements parsers, codecs, formatters, math, pagination, normalization, authorization rules, or multi-step stateful APIs where hand-picked examples miss edge interactions.

**Minimal real experiment**
- For a cart that gets a fixed discount of 10 when its total reaches 100, compare `[1, 100]` with `[100, 1]`. Both should cost 91. Also try `[1, 99]` and `[99, 1]`. Equal totals alone can hide two identical wrong answers, so check the documented price of 90.
- When a generator is available, let a mature ecosystem engine handle search and shrinking (otherwise start with a small set of valid inputs) while you write **strict valid-domain constraints** (legal enums, types, shapes, and key boundaries such as empty, Unicode, delimiters, wildcards, NaN/Inf, duplicates, or command sequences like `put -> delete -> put -> get`).
- Track effective samples that actually satisfy the invariant's preconditions, not just total generator attempts.
- Once you have a minimal counterexample, stop open-ended searching and verify it through a supported public entry point. Preserve the minimal input, seed, and environment conditions as a deterministic regression test.

**Independent oracle**
- Check algebraic laws (round-trip `decode(encode(x)) == x`, idempotence, monotonicity, ordering) or compare against a tiny reference model (`dict`/`list`)—never mirror production logic.

**False-green & false-positive pitfalls**
- **Over-constrained generators:** aggressive filtering can drop valid boundary inputs or execute near-zero effective examples, passing vacuously (`inconclusive`).
- **Shrinking breaks semantics:** always confirm a shrunk counterexample still satisfies the domain's real preconditions before reporting it.
- **Same-source oracle:** deriving expected values from the same helper or condition under test hides shared bugs.
- **Unreproducible failures:** record the seed when available, along with the minimal input and runtime/environment details.
- Exhausting random examples reports `no_violation_found` within the sample budget, not proof of absence.

**Ecosystem discovery**
- Check existing test dependencies first. Otherwise search package registries for `property-based testing <lang>` or `stateful model testing <lang>` with shrinking and seed replay support (e.g., Hypothesis, fast-check, proptest, or native fuzzing).
