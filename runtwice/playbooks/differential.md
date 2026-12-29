# 2. Metamorphic & Equivalent-Path Differential Oracle

**Trigger**
- Two implementations, policy providers, optimization tiers, caches, storage backends, or cross-language layers claim equivalent semantics (silent wrong results without crashes).

**Minimal real experiment**
- Feed the same valid and edge inputs (wildcards like `*`, delimiters, nulls, NaNs, zero values, duplicates, tie-breakers, Unicode, reordered predicates) into both real paths using identical configuration.
- Drive input generation with an existing property/fuzz engine where you supply **strict domain constraints** (valid action/resource pairs, legal state transitions) so noise stays low and real edge cases surface quickly.
- Track effective valid samples, shrink any diverging input (verifying the shrunk case stays inside the supported domain), and stop broad searching once you have a minimal counterexample to triage.

**Independent oracle**
- Compare both observable values (type-sensitively) and error/conflict/reason classifications against the contract or an independent simple reference implementation—never mirror production logic.
- Separate `candidate` divergences from `confirmed` defects by validating the counterexample through a supported public entry point (during discovery before a patch exists, a fixed revision is not required to confirm a real defect).

**False-green & false-positive pitfalls**
- Unconstrained fuzzing wastes time on illegal input combinations and masks real bugs in noise; over-tight constraints can drop real boundary inputs (like special characters or wildcards).
- A divergence alone does not prove which implementation is buggy—exclude documented behavioral differences and invalid input domains first.
- Never share mutable cache state between compared paths, and mark skipped backends or zero valid samples `inconclusive` rather than passing.

**Ecosystem discovery**
- Start with native test harnesses plus existing property-based shrinking engines. If scaling input generation, search for `differential testing <lang>` or `property-based shrinking <lang>`.
