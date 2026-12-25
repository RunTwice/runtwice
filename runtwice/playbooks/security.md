# 12. Security, AuthZ Boundaries & Abuse Resistance

**Target blind spot**
- Broken object-level authorization (IDOR / cross-tenant leaks), auth middleware bypasses, injection (SQL / shell / path traversal), secrets or PII leaked into logs/errors, and denial-of-service abuse (ReDoS, unbounded payloads, missing rate limits) that happy-path unit tests never probe.

**LLM white-box synthesis**
- Trace every untrusted entry point (HTTP route, CLI flag, webhook, file parser, deserialization) into auth checks, storage queries, filesystem paths, and error serializers.
- Enumerate the `(role, tenant, resource_owner, action)` authorization matrix and synthesize explicit negative probes: missing/expired token, cross-tenant ID, `../` path escape, oversized payload, and unescaped metacharacters.
- Keep all exploit probes strictly scoped to authorized local/test environments.

**First-choice open-source engines**
- Static & secret scanning: `semgrep`, `gitleaks`, `trivy` (dependencies/containers)
- API auth & malformed-input fuzzing: `Schemathesis` (unauthorized/4xx/5xx contracts)
- Authorization matrix contradiction solving: `z3-solver` (find role/policy combinations that unexpectedly grant access)
- Native regression tests reproducing the exact negative case (assert `401`/`403`/`400`, zero leaked stack/secret tokens, and unchanged state)
- **If scanners (`semgrep`/`gitleaks`/`trivy`/`Schemathesis`/`z3`) are not installed**: either propose installing them on demand (following `compose`'s 3-step protocol) or execute a minimal zero-dependency white-box audit (targeted regex scan for hardcoded secrets/dangerous sinks, auth-guard `runtwice run patches`, and direct HTTP/CLI negative probes). Never skip security verification or fabricate tool results.

**Deterministic judge & anti-false-green**
- Reproduce the real failure on the unpatched code (or verify the check kills a semantic patch that drops the auth/path guard via `runtwice run patches`).
- Confirm **negative** enforcement (rejected request leaves persisted state unchanged and never emits secrets/internal paths in response or logs) alongside a valid **positive** control so overly strict "always 403" bugs don't slip through.
