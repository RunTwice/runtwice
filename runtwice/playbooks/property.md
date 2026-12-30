# Property-Based & Stateful Model Testing

**Trigger**
- Code implements parsers, codecs, formatters, math, pagination, normalization, authorization rules, multi-step stateful APIs (lifecycles, rollbacks, edits), or many independent configuration dimensions where hand-picked examples miss interactions.

**Minimal real experiment**
- **Stateless algebraic / boundary check:** For a cart that gets a fixed discount of 10 when its total reaches 100, compare `[1, 100]` with `[100, 1]`. Both should cost 91. Also try `[1, 99]` and `[99, 1]`. Equal totals alone can hide two identical wrong answers, so check the documented price of 90.
- **Stateful model check (shortcut: `runtwice map stateful`):** Drive the real implementation with generated legal action sequences (for example `create -> update -> rollback -> dispatch -> delete`), verify a tiny independent reference model (`dict`/`list`) after each step, and let the engine shrink any failing sequence to a minimal reproducer.
- **Combinatorial / pairwise check (shortcut: `runtwice map combinatorial`):** When multiple independent config or feature flags interact, generate constrained pairwise or higher-order covering arrays—especially crossing global defaults, local explicit overrides, and normalization or alias-resolution collisions—so valid combinations are exercised without writing the full Cartesian product by hand.
- Write **strict valid-domain constraints** (legal enums, types, shapes, and key boundaries such as empty, Unicode, delimiters, wildcards, NaN/Inf, and duplicates) and track effective samples that actually satisfy preconditions.
- Once a minimal counterexample appears, stop open-ended searching, replay it through a supported public entry point, and land the minimal input or sequence (plus seed and environment) as a deterministic regression test in the target repository.

**High-yield blind spots passing tests miss**

| Pattern | What to check directly |
| --- | --- |
| Global default x local override | Cover `global(on/off) x local(unset/on/off)`—especially disabling globally while explicitly enabling locally |
| Normalization collisions | Test two distinct declared names/keys that collapse under case-folding, separator replacement, or aliasing (not just single-name matching) |
| Omitted vs explicit empty sentinels | Compare omitted (`UNSET`) against explicit `None`, empty string, or empty collection where tests usually pass full arguments |
| Orthogonal flag pairs | Pair independent switches (`required x multiple x default x fallback/prompt`) instead of exercising one flag at a time |
| Multi-step stateful lifecycles | Drive `create -> mutate -> rollback/retry -> consume -> delete` against a tiny independent model and shrink failing sequences |

**Independent oracle**
- Check algebraic laws (round-trip `decode(encode(x)) == x`, idempotence, monotonicity, ordering) or step-by-step agreement with a tiny reference model—always derived from the contract rather than production helpers.

**False-green & false-positive pitfalls**
- **Over-constrained generators:** aggressive filtering can drop valid boundary inputs or execute near-zero effective examples, passing vacuously (`inconclusive`).
- **Shrinking breaks semantics:** verify a shrunk counterexample still satisfies the domain's real preconditions before reporting it.
- **Same-source oracle:** deriving expected values from the same helper or condition under test hides shared bugs.
- **Unreproducible failures:** record the seed when available, along with the minimal input/sequence and runtime conditions.
- Exhausting random examples yields `no_violation_observed` within the sample budget, distinct from formal proof.

**When to combine, switch, or stop**
- Combine stateful sequences with downstream consumer assertions (`runtwice map invariants`) or a targeted fault check (`runtwice patches`) to confirm assertions catch broken state updates.
- Switch to `runtwice map formal` when the state space is small and explicit enough to exhaust, or to `runtwice map concurrency` / `runtwice map dst` when interleaving, time, or crashes drive the failure. Stop exploring once a minimal counterexample is reproduced and saved, or when effective coverage across core transitions settles the risk.

**Ecosystem discovery**
- Check existing test dependencies first. Otherwise search package registries for `property-based testing <lang>`, `stateful model testing <lang>`, or `pairwise combinatorial testing <lang>` with shrinking and seed replay support (e.g., Hypothesis rule-based state machines, fast-check commands, proptest, or native fuzzing).
