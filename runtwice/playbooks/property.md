# Property-Based Shrinking & Stateful Sequences

**Target blind spot**
- Edge-case input combinations (empty/huge/Unicode/NaN/duplicates) and multi-step stateful API sequences (`put -> delete -> put -> get`) that hand-picked unit examples miss.

**LLM white-box synthesis**
- Translate code contracts into crisp generators and independent properties (round-trip `decode(encode(x)) == x`, idempotence, monotonicity, or a tiny `dict`/`list` stateful reference model).

**First-choice open-source engines**
- Python: `Hypothesis` (`@given`, `RuleBasedStateMachine`; optional slicer: `python3 -m runtwice run hypothesis <target>`)
- TypeScript / JS: `fast-check` (`fc.property`, `fc.commands`)
- Go: `pgregory.net/rapid` · Rust: `proptest`

**Deterministic judge & anti-false-green**
- Never copy production logic into the expected value calculation.
- Save minimized concrete counterexamples so they replay deterministically across versions; zero `@given` examples executed is `inconclusive`.
