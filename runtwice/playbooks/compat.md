# 9. Cross-Version Upgrade & Storage Format Compatibility

**Target blind spot**
- An agent changes a struct, database schema, enum, or wire message and updates unit tests in the same commit: new-write/new-read passes 100%, while existing persisted data on disk or mixed-version rolling upgrades crash or corrupt silently.

**LLM white-box synthesis**
- Diff serialization structs, migrations, schema versions, and wire codecs between `before` and `after` commits.
- Generate bridge test cases where the **old revision** writes persisted artifacts/messages in interesting intermediate states and the **new revision** reads, migrates, or interoperates with them (and vice versa for rolling upgrades).

**First-choice open-source engines**
- Protobuf / gRPC breaking checks: `buf breaking`
- JSON / OpenAPI schema diffs: `jsonschema`, `oasdiff`
- Git dual-revision checkout: `git worktree` or `python3 -m runtwice.prepare` to run old-write -> new-read golden corpus tests.

**Deterministic judge & anti-false-green**
- Pin real bytes produced by the actual `before` revision (never hand-fabricate what you guess the old format looked like).
- Verify semantic round-trip equality and checksums after upgrade/migration.
