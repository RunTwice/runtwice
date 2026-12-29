# 3. Lightweight Formal Solvers & Contract Exhaustion

**Trigger**
- Small, self-contained state machines, lock/transition tables, ACL policies, or arithmetic/bit-packing guards where subtle edge combinations escape random testing.

**Minimal real experiment**
- Slice the core constraint or transition model into a minimal solver or bounded model-checking script.
- Immediately translate every solver counterexample into a real executable test against the actual codebase.

**Independent oracle**
- State the exact property and bounds checked. For one order and at most one retry, ask whether stock falls by exactly one and one receipt remains. Record the number of states or traces visited and check that the retry path was reached.

**False-green & false-positive pitfalls**
- Try a known-bad control under the same bounds. For example, commit inventory before writing the receipt. If the model still passes, revisit the property and its reachability.
- A counterexample in a simplified model is only a `hypothesis` until reproduced on real code; if real code rejects the path, tighten the model assumptions.
- Passing a bounded check says nothing outside the modeled assumptions and bounds.

**Ecosystem discovery**
- Check for existing spec/model files in the repo first. Otherwise search for `SMT solver <lang>`, `state-machine model checker`, or `bounded model checker <lang>`.
