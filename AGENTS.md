# AGENTS.md

RunTwice stays intentionally small: 3 flat commands (`map`, `patches`, `audit`), pure Python 3.10+ stdlib, zero runtime dependencies.

- Do not add wrappers around third-party fuzzers/benchmarks or generic JSON task orchestrators.
- Keep `skills/runtwice/SKILL.md` and `runtwice/SKILL.md` byte-identical.
- Run before committing:
  - `ruff check runtwice tests`
  - `python3 -B -m unittest discover -s tests -v`
