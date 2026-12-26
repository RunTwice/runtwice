"""Pure static verification matrix and on-demand playbook loader (entry -> core -> systems)."""

from __future__ import annotations

from importlib import resources

PLAYBOOK_DIR = resources.files("runtwice.playbooks")

TOPICS = (
    {
        "id": "compose",
        "tier": "entry",
        "title": "Composition, S/M/L Scaling & OSS-First Protocol",
        "situation": "Start here: scale effort to repo size and adopt mature OSS tools cleanly",
        "status": "native",
        "recommended_tools": ("runtwice map", "runtwice patches", "runtwice audit"),
    },
    {
        "id": "baseline",
        "tier": "entry",
        "title": "0. Minimal Credible Baseline (Small / Zero-Test Repos)",
        "situation": "Scripts, utility libraries, tiny CLIs, or repos with zero or mock-only tests",
        "status": "native",
        "recommended_tools": ("pytest / unittest", "vitest", "go test", "cargo test", "runtwice patches"),
    },
    {
        "id": "mutation",
        "tier": "entry",
        "title": "5. Targeted Fault Injection (Anti-False-Green)",
        "situation": "Verifying green unit/integration tests actually catch broken business logic",
        "status": "native",
        "recommended_tools": ("runtwice patches", "mutmut", "Stryker", "cargo-mutants", "gremlins"),
    },
    {
        "id": "property",
        "tier": "entry",
        "title": "Property-Based & Stateful Model Testing",
        "situation": "Edge cases in parsers, codecs, math, pagination, or stateful APIs",
        "status": "oss",
        "recommended_tools": ("Hypothesis", "fast-check", "rapid", "proptest"),
    },
    {
        "id": "e2e",
        "tier": "entry",
        "title": "11. Full-Stack & Browser E2E Closed-Loop",
        "situation": "Web apps, browser IDEs, API-backed UIs with state drift, retries, or 5xx flows",
        "status": "oss",
        "recommended_tools": ("Playwright", "Cypress", "runtwice patches"),
    },
    {
        "id": "usability",
        "tier": "entry",
        "title": "13. Usability, DX Blind-Trial & Operability",
        "situation": "Confusing CLI/API/docs, cryptic errors, config pitfalls, or UI a11y gaps",
        "status": "oss",
        "recommended_tools": ("blind-agent DX trial", "Playwright", "axe-core"),
    },
    {
        "id": "fuzz",
        "tier": "core",
        "title": "1. White-Box Gate-Breaking & Coverage/Contract Fuzzing",
        "situation": "Deep guarded parser/codec branches or OpenAPI endpoints prone to crashes/5xx",
        "status": "oss",
        "recommended_tools": ("go test -fuzz", "Schemathesis", "Atheris", "cargo-fuzz", "libFuzzer"),
    },
    {
        "id": "differential",
        "tier": "core",
        "title": "2. Metamorphic & Equivalent-Path Differential Oracle",
        "situation": "Silent wrong results across indexed/cached/dual-backend execution paths",
        "status": "oss",
        "recommended_tools": ("Hypothesis", "rapid", "fast-check", "proptest", "project-native diff tests"),
    },
    {
        "id": "invariants",
        "tier": "core",
        "title": "4. Stateful Faults, Conservation Laws & Seam Leaks",
        "situation": "Over-mocked unit tests hiding seam bugs, broken idempotency, or post-error leaks",
        "status": "oss",
        "recommended_tools": ("Testcontainers", "Toxiproxy", "handle/state ledgers"),
    },
    {
        "id": "security",
        "tier": "core",
        "title": "12. Security, AuthZ Boundaries & Abuse Resistance",
        "situation": "IDOR/cross-tenant leaks, auth bypass, injection, leaked secrets, ReDoS/unbounded payloads",
        "status": "oss",
        "recommended_tools": ("semgrep", "gitleaks", "trivy", "Schemathesis", "z3-solver"),
    },
    {
        "id": "perf",
        "tier": "core",
        "title": "8. Adversarial Performance-Cliff & Work Amplification",
        "situation": "Skewed inputs causing 100x slowdowns, N+1 amplification, or hot-path regressions",
        "status": "oss",
        "recommended_tools": ("hyperfine", "pytest-benchmark", "go test -bench", "criterion"),
    },
    {
        "id": "compat",
        "tier": "core",
        "title": "9. Cross-Version Upgrade & Storage Format Compatibility",
        "situation": "Schema/struct/wire edits that break old persisted data or rolling upgrades",
        "status": "oss",
        "recommended_tools": ("buf", "jsonschema", "git worktree"),
    },
    {
        "id": "interop",
        "tier": "core",
        "title": "10. Dirty Environment & Cross-Implementation Interop",
        "situation": "Legal edge-encoding files from other engines or 429/503/slow upstream glitches",
        "status": "oss",
        "recommended_tools": ("Toxiproxy", "DuckDB", "PyArrow", "independent parsers"),
    },
    {
        "id": "formal",
        "tier": "systems",
        "title": "3. Lightweight Formal Solvers & Contract Exhaustion",
        "situation": "State-machine deadlocks, permission/arithmetic guards, error-code leaks",
        "status": "oss",
        "recommended_tools": ("z3-solver", "Quint", "TLC / Apalache", "CrossHair", "Kani"),
    },
    {
        "id": "concurrency",
        "tier": "systems",
        "title": "7. Targeted Race Window Amplification",
        "situation": "Microsecond thread/async races, cancel-vs-retry, stale replies, TOCTOU",
        "status": "oss",
        "recommended_tools": ("RunTwice/racepin", "testing/synctest", "Frontrun", "loom", "shuttle", "Fray", "rr"),
    },
    {
        "id": "dst",
        "tier": "systems",
        "title": "6. Submodule Deterministic Simulation (DST)",
        "situation": "Rare state corruption under timers, retries, network drops, and crashes",
        "status": "native",
        "recommended_tools": (
            "runtwice audit",
            "RunTwice/subsim",
            "turmoil",
            "madsim",
            "testing/synctest",
            "OpenDST",
            "Tickloom",
            "detloop",
            "Chronos",
            "Shadow",
        ),
    },
)

TOPIC_MAP = {item["id"]: item for item in TOPICS}


def list_topics() -> dict:
    """Return the static verification matrix ordered from entry to systems."""
    rows = [
        {
            "id": item["id"],
            "tier": item["tier"],
            "title": item["title"],
            "situation": item["situation"],
            "status": item["status"],
            "recommended_tools": list(item["recommended_tools"]),
        }
        for item in TOPICS
    ]
    return {"topics": rows}


def get_topic(topic_id: str) -> dict:
    """Load one on-demand playbook markdown card."""
    key = topic_id.strip().lower()
    if key not in TOPIC_MAP:
        valid = ", ".join(item["id"] for item in TOPICS)
        raise KeyError(f"unknown topic {topic_id!r}; choose from: {valid}")
    meta = TOPIC_MAP[key]
    content = PLAYBOOK_DIR.joinpath(f"{key}.md").read_text(encoding="utf-8")
    return {
        "id": meta["id"],
        "tier": meta["tier"],
        "title": meta["title"],
        "situation": meta["situation"],
        "status": meta["status"],
        "recommended_tools": list(meta["recommended_tools"]),
        "content": content,
    }
