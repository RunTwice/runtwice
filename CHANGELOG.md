# Changelog

All notable changes to `runtwice` are documented in this file.

## [0.1.4] - 2026-12-25
### Added
- Added `baseline` (`0. Minimal Credible Baseline`) and `e2e` (`11. Full-Stack & Browser E2E Closed-Loop`) playbooks to cover small zero-test repos and full-stack Web apps/IDEs.
- Added `tier` (`entry` | `core` | `systems`) to the 14-topic verification matrix in `guidance.py` and CLI output.
- Added S/M/L project-size scaling rules and a 3-step evidence-first OSS framework recommendation protocol to `playbooks/compose.md`, plus a 30-second starting guide table to `README.md`.

## [0.1.3] - 2026-12-25
### Removed
- Removed the `doctor` command and `runtwice/doctor.py` hardcoded host-probing table to avoid unmaintainable tool enumeration and virtualenv false negatives.

### Changed
- Kept `guidance` as a pure static 12-topic verification matrix with `recommended_tools` so agents can inspect repository context directly, spot missing paradigms (e.g., fuzzing, DST, formal, concurrency), and proactively recommend/introduce mature open-source frameworks.

## [0.1.2] - 2026-12-25
### Added
- `llms.txt` agent spec, dark/light SVG logos (`assets/logo-{dark,light}.svg`), and `assets/architecture.svg`.
- Comparison table (`Why RunTwice instead of ...?`), FAQ headings, badges, and `.github/dependabot.yml`.

## [0.1.1] - 2026-12-25
### Added
- Probed standalone companion engines `RunTwice/racepin` (`concurrency`) and `RunTwice/subsim` (`dst`) in `doctor.py` and `guidance.py`.
- Linked both repositories in `playbooks/concurrency.md`, `playbooks/dst.md`, and `README.md`.

## [0.1.0] - 2026-12-25
### Added
- Initial public release: pure Python 3.10+ stdlib verification toolkit with `doctor`, 12 on-demand playbooks (`guidance`), cross-language semantic fault sandbox (`run patches`), Python AST mutator (`run mutate`), AB/BA paired comparator (`compare`), `check`/`verify`, `blueprint`, and `setup`.
