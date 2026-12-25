# RunTwice Contributor Guide

RunTwice pairs **white-box LLM synthesis** with **deterministic open-source judges** while keeping its own core minimal and dependency-free.

## Core Engineering Rules

- **Pure Python 3.10+ standard library**: do not add third-party runtime dependencies to `runtwice/`.
- **OSS-first**: prefer directing agents to mature open-source tools (`z3-solver`, `Quint`, `Schemathesis`, `Hypothesis`, `fast-check`, `go test -fuzz`, `testing/synctest`, `Frontrun`, `loom`, `madsim`, `mutmut`, `Stryker`, `hyperfine`, `buf`, `Toxiproxy`) rather than building heavy custom wrappers.
- **No static recommendation heuristics**: `doctor` reports objective local environment ground truth only.
- **Independent expectations & honest verdicts**: keep observations separate from expectations, never treat a missed trigger or noisy confidence interval as a pass (`inconclusive`), and keep `skills/runtwice/SKILL.md` and `runtwice/SKILL.md` byte-identical.
- **Verification**: run `python3 -B -m unittest discover -s tests -v` before committing changes.
