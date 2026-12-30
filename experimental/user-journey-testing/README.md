# User-Journey Testing (Experimental Skill)

This directory incubates a standalone, user-perspective QA skill outside the `runtwice` Python package and CLI.

- **Zero coupling:** Does not require installing the `runtwice` CLI, does not inject white-box source context, and is excluded from `runtwice` wheels and source package discovery (`pyproject.toml` includes only `runtwice*`).
- **Clear division of labor:**
  - White-box engineering verification focuses on fast pre-merge checks, invariants, stateful sequences, and deterministic checks, landing minimal regression tests back in the target codebase.
  - User-journey QA focuses on real end-to-end journeys, multi-SDK/version compatibility, sustained load/resource envelopes, and recovery, keeping its test assets independent.
- **Shared handoff:** Both sides exchange clues through the minimal 6-field contract (`subject`, `claim`, `conditions`, `reproducer`, `oracle`, `evidence`) documented in `SKILL.md`.

## Try it standalone

Copy `SKILL.md` into your agent client skill directory (for example `.agents/skills/user-journey-testing/SKILL.md`) in a dedicated QA workspace.

## Graduation criteria (splitting into its own repository)

Promote `experimental/user-journey-testing/` to a dedicated repository once it meets all three bars:
1. Reused across **at least 3 real projects**.
2. Validated across **at least 2 distinct product shapes** (for example CLI/SDK library, web service, stateful backend, or desktop app).
3. Consistently produces high-value user-side evidence **without reading internal source code or receiving white-box hints**.
