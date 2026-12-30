"""Lightweight verification method index, aliases, and on-demand card loader (entry -> core -> systems)."""

from __future__ import annotations

from importlib import resources

PLAYBOOK_DIR = resources.files("runtwice.playbooks")

TOPICS = (
    {
        "id": "compose",
        "tier": "entry",
        "title": "What should I run first?",
        "situation": "Decide what to test next, combine methods, and reassess after each result",
        "status": "native",
        "discovery_cues": ("project CI and existing test suites", "runtwice patches", "runtwice map <topic>"),
    },
    {
        "id": "baseline",
        "tier": "entry",
        "title": "0. Minimal Credible Baseline (Small / Zero-Test Repos)",
        "situation": "Scripts, utility libraries, tiny CLIs, or repos with zero or mock-only tests",
        "status": "native",
        "discovery_cues": ("native test runner <lang>", "runtwice patches"),
    },
    {
        "id": "mutation",
        "tier": "entry",
        "title": "5. Targeted Semantic Fault Injection",
        "situation": "Checking whether green unit/integration tests actually catch broken business logic",
        "status": "native",
        "discovery_cues": ("runtwice patches", "mutation testing framework <lang>"),
    },
    {
        "id": "property",
        "tier": "entry",
        "title": "Property-Based & Stateful Model Testing",
        "situation": "Edge cases, stateful lifecycles, action sequences, or multi-dimension configuration combinations",
        "status": "oss",
        "discovery_cues": ("property-based testing <lang>", "stateful model testing <lang>"),
    },
    {
        "id": "e2e",
        "tier": "entry",
        "title": "11. Full-Stack & Browser E2E Scope Ladder",
        "situation": "Web apps and API-backed UIs with state drift, retries, auth or 5xx flows",
        "status": "oss",
        "discovery_cues": ("browser e2e framework <stack>", "network route interception"),
    },
    {
        "id": "usability",
        "tier": "entry",
        "title": "13. Usability, DX Blind-Trial & Operability",
        "situation": "Confusing CLI/API/docs, cryptic errors, config pitfalls, or UI a11y gaps",
        "status": "oss",
        "discovery_cues": ("fresh-session CLI/API trial", "accessibility audit <stack>"),
    },
    {
        "id": "fuzz",
        "tier": "core",
        "title": "1. White-Box Gate-Breaking & Coverage/Contract Fuzzing",
        "situation": "Deep guarded parser/codec branches or API endpoints prone to crashes/5xx",
        "status": "oss",
        "discovery_cues": ("coverage-guided fuzzer <lang>", "API schema fuzzer <protocol>"),
    },
    {
        "id": "differential",
        "tier": "core",
        "title": "2. Metamorphic & Equivalent-Path Differential Oracle",
        "situation": "Single-path metamorphic relations, warm/fresh caches, multi-instance consistency, or equivalent paths",
        "status": "oss",
        "discovery_cues": ("differential testing <lang>", "independent reference implementation"),
    },
    {
        "id": "invariants",
        "tier": "core",
        "title": "4. Stateful Faults, Conservation Laws & Seam Leaks",
        "situation": "Cross-module business semantics, downstream consumer behavior, idempotency, or seam leaks",
        "status": "oss",
        "discovery_cues": ("ephemeral container/service harness <lang>", "fault-injecting proxy <protocol>"),
    },
    {
        "id": "security",
        "tier": "core",
        "title": "12. Security, AuthZ Boundaries & Abuse Resistance",
        "situation": "IDOR/cross-tenant leaks, auth bypass, injection, leaked secrets, unbounded payloads",
        "status": "oss",
        "discovery_cues": ("SAST and secret scanner <lang>", "dependency vulnerability audit <lang>"),
    },
    {
        "id": "perf",
        "tier": "core",
        "title": "8. Adversarial Performance-Cliff & Work Amplification",
        "situation": "Skewed inputs causing quadratic blowups, N+1 amplification, or hot-path regressions",
        "status": "oss",
        "discovery_cues": ("statistical benchmark harness <lang>", "work-counter profiling <lang>"),
    },
    {
        "id": "compat",
        "tier": "core",
        "title": "9. Cross-Version Upgrade & Storage Format Compatibility",
        "situation": "Schema, struct or wire edits that break old persisted data or rolling upgrades",
        "status": "oss",
        "discovery_cues": ("breaking schema checker <format>", "dual-revision git worktree test"),
    },
    {
        "id": "interop",
        "tier": "core",
        "title": "10. Dirty Environment & Cross-Implementation Interop",
        "situation": "Legal edge-encoding files from other engines or 429/503/slow upstream glitches",
        "status": "oss",
        "discovery_cues": ("HTTP/storage fault proxy", "independent parser/reader <format>"),
    },
    {
        "id": "formal",
        "tier": "systems",
        "title": "3. Lightweight Formal Solvers & Contract Exhaustion",
        "situation": "State-machine deadlocks, permission/arithmetic guards, error-code leaks",
        "status": "oss",
        "discovery_cues": ("SMT solver <lang>", "state-machine model checker"),
    },
    {
        "id": "concurrency",
        "tier": "systems",
        "title": "7. Targeted Race Window Amplification",
        "situation": "Concurrent edits, async races, lock-order inversions, or operation history consistency",
        "status": "oss",
        "discovery_cues": ("race detector <lang>", "deterministic concurrency scheduler <lang>", "thread interleaving reproducer <os>"),
    },
    {
        "id": "dst",
        "tier": "systems",
        "title": "6. Submodule Deterministic Simulation (DST)",
        "situation": "Virtual time, expiry/cleanup lifecycles, partial success, lost acks, and crash recovery",
        "status": "native",
        "discovery_cues": ("runtwice audit", "deterministic simulation testing <lang>", "virtual clock fault injection <lang>"),
    },
)

TOPIC_MAP = {item["id"]: item for item in TOPICS}

TOPIC_ALIASES: dict[str, dict[str, str]] = {
    "stateful": {
        "target": "property",
        "focus": "Generate legal action sequences against the real implementation, check a small independent model after each step, and shrink failing histories.",
    },
    "metamorphic": {
        "target": "differential",
        "focus": "Compare equivalent transformed inputs or executions on one implementation (plus a known expected control) when no full oracle exists.",
    },
    "semantic": {
        "target": "invariants",
        "focus": "Verify cross-module business invariants at the real downstream consumer (actual requests, routing, usage, or visible state), not only database rows.",
    },
    "combinatorial": {
        "target": "property",
        "focus": "Cover constrained pairwise or higher-order combinations across independent configuration or feature dimensions.",
    },
    "recovery": {
        "target": "dst",
        "focus": "Interrupt writes, drop acknowledgements, or restart mid-operation, then verify post-recovery consistency and conservation invariants.",
    },
    "temporal": {
        "target": "dst",
        "focus": "Drive expirations, timeouts, retries, and cleanup tasks with a virtual clock or controlled time boundaries.",
    },
    "consistency": {
        "target": "differential",
        "focus": "Compare warm vs fresh readers, caches, indexes, or multiple instances against the last committed state.",
    },
    "history": {
        "target": "concurrency",
        "focus": "Validate concurrent operation histories against linearizability, serializability, or contract ordering rules.",
    },
}


def list_topics() -> dict:
    """Return the lightweight method card index ordered from entry to systems."""
    rows = [
        {
            "id": item["id"],
            "tier": item["tier"],
            "title": item["title"],
            "situation": item["situation"],
            "status": item["status"],
            "discovery_cues": list(item["discovery_cues"]),
        }
        for item in TOPICS
    ]
    return {"topics": rows}


def get_topic(topic_id: str) -> dict:
    """Load one on-demand verification method card by canonical id or shortcut alias."""
    key = topic_id.strip().lower()
    alias = None
    if key in TOPIC_MAP:
        canonical = key
    elif key in TOPIC_ALIASES:
        alias = TOPIC_ALIASES[key]
        canonical = alias["target"]
    else:
        valid = ", ".join(item["id"] for item in TOPICS)
        aliases = ", ".join(TOPIC_ALIASES)
        raise KeyError(f"unknown topic {topic_id!r}; choose from: {valid} (aliases: {aliases})")
    meta = TOPIC_MAP[canonical]
    content = PLAYBOOK_DIR.joinpath(f"{canonical}.md").read_text(encoding="utf-8")
    result = {
        "id": meta["id"],
        "tier": meta["tier"],
        "title": meta["title"],
        "situation": meta["situation"],
        "status": meta["status"],
        "discovery_cues": list(meta["discovery_cues"]),
        "content": content,
    }
    if alias is not None:
        result["resolved_from"] = key
        result["focus"] = alias["focus"]
    return result
