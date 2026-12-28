# 9. Cross-Version Upgrade & Storage Format Compatibility

**Trigger**
- Changes to persisted schemas, disk formats, migrations, enums, wire messages, or public APIs where new-write/new-read tests pass while older persisted data or mixed-version upgrades fail.

**Minimal real experiment**
- Use `git worktree` (or two real revisions) to generate persisted artifacts or wire payloads from the **actual base revision**, then read, migrate, and interoperate with them on the proposed revision (and reverse for rolling upgrades).

**Independent oracle**
- Compare semantic round-trip equality, checksums, and documented compatibility rules using real bytes produced by the old revision—never hand-fabricate guesses of the old format.

**False-green & false-positive pitfalls**
- Updating tests and serialization code in the same commit only checks new-write/new-read.
- Missing migration tests for intermediate/partial states leave upgrade crashes hidden until deployment.

**Ecosystem discovery**
- Reuse existing migration fixtures and schema validators first. Otherwise search for `breaking change checker <protobuf|openapi|json-schema|sql>`.
