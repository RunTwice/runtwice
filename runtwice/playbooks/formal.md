# 3. Lightweight Formal Solvers & Contract Exhaustion

**Target blind spot**
- Subtle state-machine deadlocks, missing guard transitions, arithmetic overflow/underflow, permission/ACL bypasses, or swallowed error-code combinations that random tests rarely hit.

**LLM white-box synthesis**
- Slice a small, self-contained state machine or constraint window from source code and write a throwaway or versioned model in Python `z3-solver` or `Quint` / `TLA+`.
- When the solver finds a counterexample, **translate it into a real executable test** against the actual codebase to confirm reachability (never stop at a paper model).

**First-choice open-source engines**
- Constraints / arithmetic / access control: `z3-solver` (Python `pip install z3-solver`), `CrossHair`
- Distributed / stateful protocols: `Quint` (`quint run` / `quint verify`), `TLA+` (`TLC` / `Apalache`)

**Deterministic judge & anti-false-green**
- The solver exhaustively checks every reachable state/assignment within bounds.
- A model counterexample is only a confirmed bug once reproduced on real code; if the real code rejects the path, tighten the model assumption or document the boundary.
