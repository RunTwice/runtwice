# 2. Metamorphic & Equivalent-Path Differential Oracle

**Trigger**
- Two implementations, policy providers, optimization tiers, caches, indexes, storage backends, or multiple instances claim equivalent semantics—or a **single implementation** has known equivalence relations across transformed inputs, partitioning, retries, or warm vs fresh reads where a full expected answer is hard to write.

**Minimal real experiment**
- **Equivalent-path & consistency check (shortcut: `runtwice map consistency`):** Feed the same valid and edge inputs (wildcards like `*`, delimiters, nulls, NaNs, zero values, duplicates, tie-breakers, Unicode, reordered predicates) into both real paths (or warm cache vs fresh reader, or peer instances) after writes, updates, and rollbacks using identical configuration.
- **Single-path metamorphic check (shortcut: `runtwice map metamorphic`):** With one implementation and no complete oracle, compare transformed executions that should preserve a contract relation (for example whole vs partitioned delivery, reordered independent filters, retry after commit, or cache rebuild vs live state), paired with at least one small known-answer control so two identical wrong results stand out.
- Drive input generation with an existing property/fuzz engine using **strict domain constraints**, track effective valid samples, and shrink any diverging input while verifying it stays inside the supported domain.

**High-yield equivalence blind spots**

| Pattern | What to check directly |
| --- | --- |
| Registration / evaluation order | Swap the registration or execution order of independent rules, routes, or filters to expose accidental shadowing |
| Warm vs fresh vs peer readers | After writes or rollbacks, compare warm cache, cold restart, and peer-instance visible state |
| Reusable vs single-pass inputs | Pass a one-shot iterator/generator into paths that may register or execute more than once and verify the second pass keeps all entries |

**Independent oracle**
- Compare both observable values (type-sensitively) and error/conflict/reason classifications against the contract, the metamorphic relation, or a tiny independent reference—keeping mutable caches isolated between compared paths.
- Separate `candidate` divergences from `confirmed` defects by validating the counterexample through a supported public entry point (during discovery before a patch exists, a fixed revision is not required to confirm a real defect).

**False-green & false-positive pitfalls**
- Unconstrained fuzzing wastes time on illegal combinations and hides real bugs in noise; over-tight constraints can drop real boundary inputs.
- A divergence alone leaves open which side is wrong—exclude documented differences and invalid domains first, and include a known-answer control to guard against shared wrong answers.
- Mark skipped backends or zero valid samples `inconclusive` rather than passing.

**When to combine, switch, or stop**
- Combine with stateful action sequences (`runtwice map property`) to compare cold vs warm or peer instances after random edits and rollbacks, and assert at the real downstream consumer (`runtwice map invariants`).
- Switch to `runtwice map dst` or `runtwice map concurrency` if divergence appears only under timing, retries, or concurrent updates. Stop broad comparison once a minimal reproducible divergence is ready to verify, or record `no_violation_observed` for the tested equivalence scope.

**Ecosystem discovery**
- Start with native test harnesses plus existing property-based shrinking engines. If scaling input generation, search for `differential testing <lang>`, `metamorphic testing <lang>`, or `property-based shrinking <lang>`.
