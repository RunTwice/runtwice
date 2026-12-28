# 1. White-Box Gate-Breaking & Fuzzing

**Trigger**
- Parsers, decoders, validators, compression/archive handlers, or HTTP/RPC endpoints guarded by multi-layer checks where crafted inputs can panic, crash, loop, or return unhandled 5xx.

**Minimal real experiment**
- Read entry guards in source and craft valid "gate-breaking" seed inputs that pass outer checks and reach deep logic immediately.
- Run the language fuzzing engine with a bounded time budget; on Go, use `-run='^$'` so unit tests do not block fuzz baseline execution. On GCC-only C/C++ hosts without `libFuzzer`, compile a structured harness with `-fsanitize=address,undefined`.

**Independent oracle**
- Check crashes, sanitizer reports (ASan/UBSan/MSan), unbounded allocations/timeouts, unexpected 5xx, and round-trip invariants rather than panic absence alone.

**False-green & false-positive pitfalls**
- Reaching the timeout reports `no_violation_found` within that budget, never bug freedom.
- An unmatched filter or zero executions is `inconclusive`. Always preserve the minimized failing corpus and a 1-line deterministic replay command.

**Ecosystem discovery**
- Prefer built-in language fuzzers and existing corpus directories first. Otherwise search GitHub/registries for `coverage-guided fuzzer <lang>` or `OpenAPI/GraphQL schema fuzzer`.
