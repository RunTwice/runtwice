# 13. Usability, DX Blind-Trial & Operability

**Target blind spot**
- Unclear docs or `--help` output missing required schemas, cryptic error messages, raw stack traces/panics on bad user input, UI double-submit or endless spinners on slow/500 responses, broken keyboard navigation/accessibility, and silent misconfigurations that frustrate real users and operators (distinct from subjective visual taste, which stays with human review).

**LLM white-box synthesis**
- **Zero-context blind-agent DX trial**: spawn a fresh isolated agent with **no source access**—only `README`, `--help`, and public API docs—and ask it to install, complete the Quick Start, and try intentionally malformed inputs. Every stall, wrong guess, or retry it hits is concrete friction evidence.
- For Web UIs, list the critical user recovery paths (slow network, 429/500 error, repeated click on submit, keyboard-only navigation, narrow viewport).
- For services/CLIs, list missing/invalid config inputs and check that startup fails fast with clear, actionable diagnostics and non-zero exit codes.

**First-choice open-source engines**
- **UI accessibility & recovery**: `Playwright` + `axe-core` (`@axe-core/playwright`) + `page.route()` for deterministic 3s latency and 500/429 injection
- **CLI / API DX**: zero-context blind-agent trial + native help/stderr/exit-code tests
- **Visual / aesthetic polish**: screenshots reviewed by humans (do not pretend automated pixel checks measure taste)

**Deterministic judge & anti-false-green**
- Record the exact verbatim command, stderr/UI trace, and stall count from the blind-agent trial—never paraphrase friction away.
- Assert actionable error text (names the bad flag/field/env var and expected format), non-zero exit code on invalid input, zero uncaught `pageerror`/console errors, zero duplicate requests on rapid double-click, and zero critical `axe-core` violations.
- Pair every DX/UX fix with a regression test (e.g., asserting `--help` contains the required schema example or a 500 response surfaces a recoverable UI message).
