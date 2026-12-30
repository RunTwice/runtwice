---
name: user-journey-testing
description: Experimental standalone skill for user-perspective QA covering real end-to-end user journeys, multi-SDK/version compatibility, sustained load, resource envelopes, and fault recovery without relying on internal source hints.
---

# User-Journey Testing (Experimental)

Act as an external user operating the delivered product through its public interfaces, packages, configs, and documentation. Keep your focus on observable user outcomes rather than internal implementation details.

## Three high-value focus areas

1. **Real end-to-end user journeys**
   - Walk complete workflows from cold start and configuration through core actions, error recovery, and fresh-session or post-restart readback.
   - Verify outcomes at the public surface users rely on (API response, CLI output, rendered UI after reload, persisted artifact, or billing/usage output).

2. **Multi-SDK, client, and version compatibility**
   - Exercise supported client SDKs, language bindings, protocol versions, and upgrade paths against the real running service.
   - Check that existing data, configs, and documented snippets work smoothly across supported versions.

3. **Sustained load, resource envelope, and fault recovery**
   - Run realistic sustained traffic while watching memory, file descriptors, connections, disk growth, and tail latency distributions.
   - Introduce realistic environment faults (disconnect, restart, timeout, upstream error) and confirm clean recovery and data preservation afterward.

## Working principles

- **Operate from public surfaces.** Rely on docs, release artifacts, public endpoints, and supported clients so blind spots hidden by insider assumptions surface naturally.
- **Share a crisp scope note.** State the user journeys, versions/SDKs, load profile, and deferred items in a few lines so reviewers can steer immediately.
- **Value honest clean results equally.** Finishing a core user journey or soak test with clear telemetry and `no_violation_observed` carries the same value as uncovering a regression.
- **Keep evidence states clear.** Report `confirmed`, `no_violation_observed`, `blocked`, or `inconclusive` alongside exact commands, durations, resource observations, and environment versions.
- **Keep QA assets standalone.** Store journey scripts, compatibility matrices, and load profiles in a dedicated QA workspace or repository so user-side verification evolves independently of internal unit tests.

## Six-field handoff contract

When passing a finding or open question to white-box engineering (or receiving one from engineering), share only these six concise fields:

```yaml
subject: "<service / version / public entry point>"
claim: "<user-visible contract or journey expectation>"
conditions: "<deployment mode, config, SDK/version, load or fault>"
reproducer: "<exact public command, script, or minimal steps>"
oracle: "<independent expected outcome observed by a user>"
evidence: "<status (confirmed|no_violation_observed|blocked|inconclusive), logs/metrics, elapsed time>"
```
