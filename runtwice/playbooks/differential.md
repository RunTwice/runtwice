# 2. Metamorphic & Equivalent-Path Differential Oracle

**Trigger**
- Two implementations, optimization tiers, caches, storage backends, or cross-language layers claim equivalent semantics (silent wrong results without crashes).

**Minimal real experiment**
- Feed the same valid and edge inputs (nulls, NaNs, zero values, duplicates, tie-breakers, Unicode, reordered predicates) into both real paths using identical configuration.
- Shrink any diverging input to the smallest standalone reproducer before deciding which side is wrong.

**Independent oracle**
- Compare both observable values (type-sensitively) and error/conflict classifications against the contract or an independent simple reference implementation.

**False-green & false-positive pitfalls**
- A divergence alone does not prove which implementation is buggy—exclude documented behavioral differences and invalid input domains first.
- Never share mutable cache state between compared paths, and mark skipped backends `inconclusive` rather than passing.

**Ecosystem discovery**
- Start with native test harnesses plus existing randomized generators. If scaling input generation, search for `differential testing <lang>` or `property-based shrinking <lang>`.
