# RunTwice Contributor Guide

RunTwice pairs **white-box LLM synthesis** with **deterministic open-source judges** while keeping its own core minimal and dependency-free.

## Core Engineering Rules

- **Pure Python 3.10+ standard library**: do not add third-party runtime dependencies to `runtwice/`.
- **OSS-first**: keep `guidance` as a clean, non-exhaustive verification matrix that helps agents spot missing paradigms and recommend/introduce mature open-source tools directly (never build fragile host-probing scripts or heavy wrappers).
- **Independent expectations & honest verdicts**: keep observations separate from expectations, never treat a missed trigger or noisy confidence interval as a pass (`inconclusive`), and keep `skills/runtwice/SKILL.md` and `runtwice/SKILL.md` byte-identical.
- **Verification**: run `python3 -B -m unittest discover -s tests -v` before committing changes.
