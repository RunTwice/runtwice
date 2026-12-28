# 10. Dirty Environment & Cross-Implementation Interop

**Trigger**
- Code consumes external formats (JSON, CSV, Parquet, Markdown, HTTP chunking, archives) or talks to unreliable upstreams (throttling `429`/`503`, slow headers, truncated streams, eventual consistency).

**Minimal real experiment**
- Produce legal edge-case payloads with an independent library/client (unusual encodings, quoting, Unicode, boundary chunks) and route traffic through a local fault proxy injecting delays, resets, or burst errors followed by recovery.

**Independent oracle**
- Assert record-level parity against the independent reader/spec and verify bounded retries with clean state recovery once injected glitches stop.

**False-green & false-positive pitfalls**
- Testing only against fixtures written by the same library misses spec-compliant inputs from other implementations.
- Verify injected upstream faults actually hit (`faults_hit > 0`); otherwise mark `inconclusive`.

**Ecosystem discovery**
- Check existing test fixtures and mock proxies first. Otherwise search for `independent <format> parser <lang>` or `programmable HTTP/TCP fault proxy`.
