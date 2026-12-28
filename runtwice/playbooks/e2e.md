# 11. Full-Stack & Browser E2E Closed-Loop

**Target blind spot**
- Web apps, admin dashboards, and browser-based IDEs where unit and API tests pass while real user flows break: broken auth/permission flows, stale UI state after mutations, hung cancel/abort buttons, uncaught console errors, or toast messages claiming success when backend persistence failed.

**LLM white-box synthesis**
- Read frontend routes, state stores, API handlers, and persistence layers together to trace 2–4 critical end-to-end user journeys (create → mutate → cancel/retry → reload to prove persistence, plus unauthorized access and error recovery).
- Synthesize deterministic fault-injection rules (429/500/slow response/dropped request) at the real network boundary rather than mocking out client hooks or API clients.

**First-choice open-source engines**
- **Playwright** (preferred across JS/TS/Python; built-in `page.route()` for deterministic network fault and latency injection, trace viewer, and auto-waiting locators)
- **Cypress** (alternative when already standardized in the repository)
- Combine with `runtwice patches` on a critical frontend/backend handler to verify E2E assertions actually fail when behavior regresses.

**Deterministic judge & anti-false-green**
- Fail the test on any unexpected uncaught `pageerror`, `console.error`, or HTTP `5xx` response during the journey.
- Verify **actual backend/storage state or a hard page reload** after UI mutations—never trust an optimistic toast or badge alone.
- Inject at least one real error/timeout via `page.route()` (or a local fault proxy) to prove the UI surfaces a recoverable error instead of spinning forever or swallowing the failure silently.

**Degraded / headless-host audit**
- When the current host lacks browser binaries, PostgreSQL/Redis, or a full runnable stack, do **not** claim runtime E2E coverage or silently skip the layer. Switch explicitly to a **static anti-false-green audit** of `e2e/` shared fixtures, assertion coverage (`pageerror`, `console.error`, unexpected HTTP `5xx`, post-mutation `reload`, `page.route()` fault injection), and CI execution scope (how many specs CI actually runs), and mark runtime E2E as **unverified on this host**.
