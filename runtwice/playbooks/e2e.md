# 11. Full-Stack & Browser E2E Scope Ladder

**Trigger**
- Web apps, dashboards, or API-backed UIs where unit tests pass while auth flows, stale client state, failed saves, retries, or HTTP 5xx paths break for real users.

**Minimal real experiment**
- Execute at the highest layer supported by the current environment using the **L1 → L4 scope ladder**:
  - **L1 (Component/Unit)**: real component or handler logic in isolation.
  - **L2 (Cross-layer Contract)**: real backend serialization/validation bytes fed into real frontend parsing/types (no browser required).
  - **L3 (Real Service + DB)**: real HTTP server, migrations, and storage with direct API assertions.
  - **L4 (Full Browser E2E)**: real browser flow (create → mutate → error/retry → hard reload) plus network fault interception.

**Independent oracle**
- At L3/L4, verify persisted backend state or post-reload UI state—never trust an optimistic toast alone. Fail on unexpected `pageerror`, `console.error`, or HTTP 5xx responses.
- Inject at least one deterministic network error/timeout to verify recoverable UI handling.

**False-green & false-positive pitfalls**
- Do not claim L4 user-flow coverage from L1/L2 runs or static fixture inspection; explicitly narrow claims to the highest executed layer and mark missing layers `unverified`.
- Mocked client API hooks hide serialization drift, middleware order, and real database constraints.

**Ecosystem discovery**
- Inspect existing CI workflows, compose files, devcontainers, and `e2e/` scripts first. If adding E2E or contract checks, search GitHub for `browser e2e <stack>` or `network fault interception <lang>`.
