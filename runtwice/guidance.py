"""Pure verification capability matrix: compose + 10 White-Box x Deterministic OSS paradigms.

No host probing or hardcoded binary scanning: agents read the target repository directly,
identify missing paradigms that fit the codebase, and proactively recommend/introduce
mature open-source frameworks (checking only the specific tool they plan to run).
"""

from __future__ import annotations

from pathlib import Path

PLAYBOOKS_DIR = Path(__file__).resolve().parent / "playbooks"

TOPICS = (
    {
        "id": "compose",
        "title": "Cost-Tiered Composition & OSS-First Blueprint",
        "situation": "Decide what to skip, spot missing verification paradigms, adopt OSS frameworks, tier into fast/gate/soak",
        "status": "bridge",
        "recommended_tools": ("runtwice-patches", "runtwice-compare"),
    },
    {
        "id": "fuzz",
        "title": "1. White-Box Gate-Breaking & Coverage/Contract Fuzzing",
        "situation": "Deep guarded parser/codec branches or OpenAPI endpoints prone to crashes/5xx",
        "status": "bridge",
        "recommended_tools": ("go test -fuzz", "Schemathesis", "Atheris", "cargo-fuzz", "libFuzzer"),
    },
    {
        "id": "differential",
        "title": "2. Metamorphic & Equivalent-Path Differential Oracle",
        "situation": "Silent wrong results across indexed/cached/dual-backend execution paths",
        "status": "native",
        "recommended_tools": ("Hypothesis", "rapid", "fast-check", "proptest", "runtwice check"),
    },
    {
        "id": "formal",
        "title": "3. Lightweight Formal Solvers & Contract Exhaustion",
        "situation": "State-machine deadlocks, permission/arithmetic guards, error-code leaks",
        "status": "oss",
        "recommended_tools": ("z3-solver", "Quint", "TLC / Apalache", "CrossHair", "Kani"),
    },
    {
        "id": "invariants",
        "title": "4. Stateful Faults, Conservation Laws & Seam Leaks",
        "situation": "Over-mocked unit tests hiding seam bugs, broken idempotency, or post-error leaks",
        "status": "oss",
        "recommended_tools": ("Testcontainers", "Toxiproxy", "handle/state ledgers"),
    },
    {
        "id": "mutation",
        "title": "5. Incremental High-Semantic Diff Mutation",
        "situation": "Green tests on risky diff: prove semantic business faults cannot slip through",
        "status": "bridge",
        "recommended_tools": ("runtwice run patches", "runtwice run mutate", "mutmut", "Stryker", "cargo-mutants"),
    },
    {
        "id": "dst",
        "title": "6. Submodule Deterministic Simulation (DST)",
        "situation": "Rare state corruption under timers, retries, network drops, and crashes",
        "status": "guide",
        "recommended_tools": ("RunTwice/subsim", "madsim", "turmoil", "testing/synctest", "Shadow", "Hermit"),
    },
    {
        "id": "concurrency",
        "title": "7. Targeted Race Window Amplification",
        "situation": "Microsecond thread/async races, cancel-vs-retry, stale replies, TOCTOU",
        "status": "native",
        "recommended_tools": ("RunTwice/racepin", "testing/synctest", "Frontrun", "loom", "shuttle", "Fray", "rr"),
    },
    {
        "id": "perf",
        "title": "8. Adversarial Performance-Cliff & Work Amplification",
        "situation": "Skewed inputs causing 100x slowdowns, N+1 amplification, or hot-path regressions",
        "status": "bridge",
        "recommended_tools": ("runtwice compare", "hyperfine", "deterministic work counters"),
    },
    {
        "id": "compat",
        "title": "9. Cross-Version Upgrade & Storage Format Compatibility",
        "situation": "Schema/struct/wire edits that break old persisted data or rolling upgrades",
        "status": "oss",
        "recommended_tools": ("buf", "jsonschema", "git worktree", "runtwice.prepare"),
    },
    {
        "id": "interop",
        "title": "10. Dirty Environment & Cross-Implementation Interop",
        "situation": "Legal edge-encoding files from other engines or 429/503/slow upstream glitches",
        "status": "oss",
        "recommended_tools": ("Toxiproxy", "DuckDB", "PyArrow", "independent parsers"),
    },
    {
        "id": "property",
        "title": "Property-Based Shrinking & Stateful Sequences",
        "situation": "Round-trip codecs, range math, and stateful API sequences with auto-shrinking",
        "status": "bridge",
        "recommended_tools": ("Hypothesis", "fast-check", "rapid", "proptest"),
    },
)

TOPIC_MAP = {item["id"]: item for item in TOPICS}


def list_topics() -> dict:
    """Return the pure static verification matrix (no host probing)."""
    rows = [
        {
            "id": item["id"],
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
        "title": meta["title"],
        "situation": meta["situation"],
        "status": meta["status"],
        "recommended_tools": list(meta["recommended_tools"]),
        "content": content,
    }
