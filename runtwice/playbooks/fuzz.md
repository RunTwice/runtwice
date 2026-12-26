# 1. White-Box Gate-Breaking & Coverage/Contract Fuzzing

**Target blind spot**
- Deep parser, decoder, validator, or HTTP/OpenAPI branches guarded by multi-layer checks that naive random bytes never penetrate, leading to crashes, panics, or unhandled 5xx responses.

**LLM white-box synthesis**
- Read uncovered or newly changed branch guards in source code, solve the entry conditions by reasoning, and synthesize valid "gate-breaking" seed inputs or schema examples that reach deep logic immediately.

**First-choice open-source engines**
- Go: built-in `go test -fuzz=FuzzXxx -fuzztime=10s` (extract minimized corpus files directly from `testdata/fuzz/`)
- OpenAPI / GraphQL: `Schemathesis` (`schemathesis run <schema_or_url> --max-examples=100`)
- Python / Rust / C++: `Atheris`, `cargo-fuzz`, `libFuzzer`

**Deterministic judge & anti-false-green**
- Exhausting a time budget proves `no_violation_found` within that budget—never bug-freedom.
- Zero executions or an unmatched target filter must be `inconclusive`.
- Always preserve the minimized corpus file and 1-line deterministic replay command.
