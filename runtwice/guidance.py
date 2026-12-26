"""Pure verification capability matrix: compose + 15 paradigms across correctness, perf, security, usability.

No host probing or hardcoded binary scanning: agents read the target repository directly,
scale effort to project size (S / M / L), run Discover -> Reproduce -> Verify, identify
missing paradigms that fit the codebase, and proactively recommend/introduce mature OSS frameworks.
"""

from __future__ import annotations

from pathlib import Path

PLAYBOOKS_DIR = Path(__file__).resolve().parent / "playbooks"

TOPICS = (
    {
        "id": "compose",
        "tier": "entry",
        "title": "Cost-Tiered Composition & Discover-Reproduce-Verify Loop",
        "situation": "Scale effort (S/M/L), spot missing paradigms, adopt OSS frameworks, tier into fast/gate/soak",
        "status": "bridge",
        "recommended_tools": ("runtwice run patches", "runtwice compare"),
    },
    {
        "id": "baseline",
        "tier": "entry",
        "title": "0. Minimal Credible Baseline (Small & Zero-Test Repos)",
        "situation": "Small scripts, libs, or legacy repos with 0 tests or brittle mock-only checks",
        "status": "guide",
        "recommended_tools": ("pytest", "unittest", "vitest", "go test", "cargo test", "runtwice run patches"),
    },
    {
        "id": "mutation",
        "tier": "entry",
        "title": "5. Incremental High-Semantic Diff Mutation",
        "situation": "Green tests on risky diff: prove semantic business faults cannot slip through",
        "status": "bridge",
        "recommended_tools": ("runtwice run patches", "runtwice run mutate", "mutmut", "Stryker", "cargo-mutants"),
    },
    {
        "id": "property",
        "tier": "entry",
        "title": "Property-Based Shrinking & Stateful Sequences",
        "situation": "Round-trip codecs, range math, and stateful API sequences with auto-shrinking",
        "status": "bridge",
        "recommended_tools": ("Hypothesis", "fast-check", "rapid", "proptest"),
    },
    {
        "id": "e2e",
        "tier": "entry",
        "title": "11. Full-Stack & Browser E2E Closed-Loop",
        "situation": "Web apps, dashboards, and browser IDEs with UI/backend state drift or error-recovery bugs",
        "status": "oss",
        "recommended_tools": ("Playwright", "Cypress", "runtwice run patches"),
    },
    {
        "id": "usability",
        "tier": "entry",
        "title": "13. Usability, DX Blind-Trial & Operability",
        "situation": "Confusing docs/--help, cryptic errors, UI double-submit/slow-network traps, a11y gaps",
        "status": "guide",
        "recommended_tools": ("blind-agent DX trial", "Playwright", "axe-core"),
    },
    {
        "id": "fuzz",
        "tier": "core",
        "title": "1. White-Box Gate-Breaking & Coverage/Contract Fuzzing",
        "situation": "Deep guarded parser/codec branches or OpenAPI endpoints prone to crashes/5xx",
        "status": "bridge",
        "recommended_tools": ("go test -fuzz", "Schemathesis", "Atheris", "cargo-fuzz", "libFuzzer"),
    },
    {
        "id": "differential",
        "tier": "core",
        "title": "2. Metamorphic & Equivalent-Path Differential Oracle",
        "situation": "Silent wrong results across indexed/cached/dual-backend execution paths",
        "status": "native",
        "recommended_tools": ("Hypothesis", "rapid", "fast-check", "proptest", "runtwice check"),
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
        "status": "bridge",
        "recommended_tools": ("runtwice compare", "hyperfine", "k6", "deterministic work counters"),
    },
    {
        "id": "compat",
        "tier": "core",
        "title": "9. Cross-Version Upgrade & Storage Format Compatibility",
        "situation": "Schema/struct/wire edits that break old persisted data or rolling upgrades",
        "status": "oss",
        "recommended_tools": ("buf", "jsonschema", "git worktree", "runtwice.prepare"),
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
        "status": "native",
        "recommended_tools": ("RunTwice/racepin", "testing/synctest", "Frontrun", "loom", "shuttle", "Fray", "rr"),
    },
    {
        "id": "dst",
        "tier": "systems",
        "title": "6. Submodule Deterministic Simulation (DST)",
        "situation": "Rare state corruption under timers, retries, network drops, and crashes",
        "status": "native",
        "recommended_tools": (
            "runtwice dst",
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
    """Return the pure static verification matrix ordered from entry to systems."""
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
    """Load one on-demand verification playbook card."""
    key = topic_id.strip().lower()
    if key not in TOPIC_MAP:
        valid = ", ".join(TOPIC_MAP)
        raise KeyError(f"unknown guidance topic {topic_id!r}; choose from: {valid}")
    meta = TOPIC_MAP[key]
    path = PLAYBOOKS_DIR / f"{key}.md"
    content = path.read_text(encoding="utf-8")
    return {
        "id": meta["id"],
        "tier": meta["tier"],
        "title": meta["title"],
        "situation": meta["situation"],
        "status": meta["status"],
        "recommended_tools": list(meta["recommended_tools"]),
        "content": content,
    }
