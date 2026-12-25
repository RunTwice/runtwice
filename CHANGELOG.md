# Changelog

All notable changes to `runtwice` are documented in this file.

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
