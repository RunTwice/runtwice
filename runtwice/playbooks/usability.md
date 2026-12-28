# 13. Usability, DX Blind-Trial & Operability

**Trigger**
- New CLI commands, SDK APIs, config schemas, error messages, docs, or user-facing UI where functionality works for the author but confuses first-time users.

**Minimal real experiment**
- Run a fresh-context trial using only the public README, `--help`, or docs to complete a core task from scratch; record every dead end, missing flag, or misleading error.
- For UI surfaces, run real keyboard navigation and automated accessibility checks on rendered pages.

**Independent oracle**
- Grade against clear task completion without peeking at source code, actionable error messages (cause + next step), zero broken documented commands, and explicit accessibility violation thresholds.

**False-green & false-positive pitfalls**
- Reading implementation source during the trial hides real docs gaps.
- Treat subjective taste separately from concrete failures (wrong exit code, uncopyable snippet, silent fallback, unreadable contrast).

**Ecosystem discovery**
- Check existing docs-link checks, CLI snapshot tests, and UI audit jobs first. Otherwise search for `accessibility audit <stack>`, `CLI snapshot testing`, or `docs link checker`.
