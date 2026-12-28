# 12. Security, AuthZ Boundaries & Abuse Resistance

**Trigger**
- Untrusted input enters routes, webhooks, CLI flags, parsers, archive extractors, file paths, or multi-tenant/RBAC authorization checks.

**Minimal real experiment**
- Enumerate the `(role, tenant, resource_owner, action)` matrix and synthesize targeted negative probes on authorized local/test targets: missing/expired credentials, cross-tenant IDs, `../` path traversal, oversized/malformed payloads, and metacharacters.
- Keep valid positive controls alongside every negative probe.

**Independent oracle**
- Verify rejection status (`401`/`403`/`400`), unchanged persisted state, bounded resource use, and zero secret/PII/internal-path leaks in responses or logs—while the positive control still succeeds.

**False-green & false-positive pitfalls**
- Overly strict guards that always return `403` pass negative-only tests; always pair with a valid positive control.
- Static scanner hits remain `hypothesis` until reachability is reproduced against real code.

**Ecosystem discovery**
- Run scanners already configured in repo CI first. When absent, search for `SAST <lang>`, `secret scanner`, `dependency vulnerability audit <lang>`, or `API authorization fuzzing`—or perform targeted negative runtime probes directly.
