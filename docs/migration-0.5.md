# Upgrading RunTwice from 0.4 to 0.5

RunTwice stays intentionally small: three flat commands (`map`, `patches`, `audit`), pure Python 3.10+ stdlib, and zero runtime dependencies. This release has no breaking CLI or JSON changes.

## Install and refresh the skill

```sh
uv tool install --force git+https://github.com/RunTwice/runtwice.git@v0.5.0
runtwice --version
runtwice map --install-skill --dry-run
```

Check for `runtwice 0.5.0`. Review local edits in `.agents/skills/runtwice/SKILL.md` before replacing it, then run `runtwice map --install-skill` and `runtwice map --check` from your project root (passing the same `--client` if you installed for a specific client).

## What is new in 0.5

- **8 shortcut aliases** in `runtwice map`: `stateful`, `metamorphic`, `semantic`, `combinatorial`, `recovery`, `temporal`, `consistency`, and `history`. Each resolves to its canonical card and prints a focused one-line hint (`resolved_from` and `focus` in `--json`). The canonical 16-topic list returned by `runtwice map --json` is unchanged.
- **One-hop `SKILL.md` routing (2.6 KB)** jumps directly from observed code/test signals to one checklist card instead of requiring a two-hop browse through the full index. In a [27-slot cross-language pilot](../benchmarks/method-discovery-pilot.md), direct card loading rose to `9/9` across Go, JavaScript, and Python with lower total token usage than the native baseline.
- **High-yield blind-spot checklists** added to `property.md`, `invariants.md`, and `differential.md`, plus the restored `2×2` verification comparison matrix in `compose.md`.
- **Incubating user-journey QA skill** under `experimental/user-journey-testing/` (kept outside the Python package and wheel).
