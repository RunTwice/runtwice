# 4. Stateful Faults, Conservation Laws & Seam Leaks

**Target blind spot**
- Unit tests full of `MagicMock` stay green while real integration seams break (middleware ordering, config wiring, serialization mismatch) or mid-flight failures leave **corrupted state, broken idempotency, or leaked files/handles/tasks**.

**LLM white-box synthesis**
- Read state transitions and cleanup paths to derive **internal conservation laws** that must hold regardless of failures (total balances, refcounts, open file/socket/task counts, no orphan rows/temp files).
- Identify dangerous mid-flight interruption points (after write / before ack, timeout + client retry).

**First-choice open-source engines**
- Hermetic seams: `Testcontainers`, in-process embedded DBs/servers, real serialization & auth middleware (avoid mocking core internal seams!).
- Network/dependency faults: `Toxiproxy` (latency, reset, partial cut, bandwidth limits).

**Deterministic judge & anti-false-green**
- Assert both external return values AND post-failure internal conservation/leak ledgers.
- Prove the fault actually triggered (`target_faults_hit > 0` or required event order via `runtwice check`); an unhit fault is `inconclusive`.
