# Composition, Evidence Tiers & Discovery Protocol

**Trigger**
- Reviewing a non-trivial change, investigating a suspected defect, or evaluating whether a test suite catches real regressions. Skip this protocol for trivial copy or formatting edits.

**Minimal real experiment**
- Prefer the smallest real execution that settles the question over diff-only speculation.
- Use a 2×2 control matrix when verifying a fix or new test: `[old test / new test] × [intact / broken or base revision]`.
- Keep one adjacent case that must continue to pass so overly strict checks do not slip through.

**Independent oracle**
- Derive expected results from the contract, specification, or an independent reference—never by copying production logic into assertions.
- Label every claim accurately: `hypothesis` (static reasoning only), `observed` (executed behavior, contract unclear), `confirmed` (executed + violates clear contract + control passed), or `unverified` (environment or evidence insufficient).

**False-green & false-positive pitfalls**
- Diff-only adversarial review creates unreachable false positives; never promote a hypothesis to `confirmed` without real execution.
- Passing commands that ran zero tests, skipped target cases, timed out, or failed to compile provide zero regression protection.

**Ecosystem discovery**
- Check repository CI, lockfiles, and existing test helpers first; reuse native commands whenever they answer the question faster.
- When a real gap remains, search GitHub or the language package registry by `<language> + <verification primitive>` and prefer active, minimal-footprint, deterministically replayable tools.
