"""Paged verification capability map: compose + 10 White-Box x Deterministic OSS paradigms."""

from __future__ import annotations

from pathlib import Path

from .doctor import probe_engines

PLAYBOOKS_DIR = Path(__file__).resolve().parent / "playbooks"

TOPICS = (
    {
        "id": "compose",
        "title": "Cost-Tiered Composition & OSS-First Blueprint",
        "situation": "Decide what to skip, pick 1-3 paradigms, adopt OSS tools, tier into fast/gate/soak",
        "status": "bridge",
        "engines": ("runtwice-patches", "runtwice-compare"),
    },
    {
        "id": "fuzz",
        "title": "1. White-Box Gate-Breaking & Coverage/Contract Fuzzing",
        "situation": "Deep guarded parser/codec branches or OpenAPI endpoints prone to crashes/5xx",
        "status": "bridge",
        "engines": ("go-fuzz", "schemathesis", "cargo"),
    },
    {
        "id": "differential",
        "title": "2. Metamorphic & Equivalent-Path Differential Oracle",
        "situation": "Silent wrong results across indexed/cached/dual-backend execution paths",
        "status": "native",
        "engines": ("hypothesis",),
    },
    {
        "id": "formal",
        "title": "3. Lightweight Formal Solvers & Contract Exhaustion",
        "situation": "State-machine deadlocks, permission/arithmetic guards, error-code leaks",
        "status": "oss",
        "engines": ("z3-solver", "quint"),
    },
    {
        "id": "invariants",
        "title": "4. Stateful Faults, Conservation Laws & Seam Leaks",
        "situation": "Over-mocked unit tests hiding seam bugs, broken idempotency, or post-error leaks",
        "status": "oss",
        "engines": (),
    },
    {
        "id": "mutation",
        "title": "5. Incremental High-Semantic Diff Mutation",
        "situation": "Green tests on risky diff: prove semantic business faults cannot slip through",
        "status": "bridge",
        "engines": ("runtwice-patches", "runtwice-mutate", "mutmut"),
    },
    {
        "id": "dst",
        "title": "6. Submodule Deterministic Simulation (DST)",
        "situation": "Rare state corruption under timers, retries, network drops, and crashes",
        "status": "guide",
        "engines": ("subsim", "go-synctest", "hypothesis"),
    },
    {
        "id": "concurrency",
        "title": "7. Targeted Race Window Amplification",
        "situation": "Microsecond thread/async races, cancel-vs-retry, stale replies, TOCTOU",
        "status": "native",
        "engines": ("racepin", "go-synctest", "frontrun"),
    },
    {
        "id": "perf",
        "title": "8. Adversarial Performance-Cliff & Work Amplification",
        "situation": "Skewed inputs causing 100x slowdowns, N+1 amplification, or hot-path regressions",
        "status": "bridge",
        "engines": ("runtwice-compare", "hyperfine"),
    },
    {
        "id": "compat",
        "title": "9. Cross-Version Upgrade & Storage Format Compatibility",
        "situation": "Schema/struct/wire edits that break old persisted data or rolling upgrades",
        "status": "oss",
        "engines": ("buf",),
    },
    {
        "id": "interop",
        "title": "10. Dirty Environment & Cross-Implementation Interop",
        "situation": "Legal edge-encoding files from other engines or 429/503/slow upstream glitches",
        "status": "oss",
        "engines": (),
    },
    {
        "id": "property",
        "title": "Property-Based Shrinking & Stateful Sequences",
        "situation": "Round-trip codecs, range math, and stateful API sequences with auto-shrinking",
        "status": "bridge",
        "engines": ("hypothesis", "npx"),
    },
)

TOPIC_MAP = {item["id"]: item for item in TOPICS}


def list_topics() -> dict:
    """Return the compact capability map annotated with actually installed local engines."""
    probed = {e["id"]: e["status"] for e in probe_engines()}
    rows = []
    for item in TOPICS:
        local = {eid: probed.get(eid, "missing") for eid in item["engines"]}
        rows.append({
            "id": item["id"],
            "title": item["title"],
            "situation": item["situation"],
            "status": item["status"],
            "local_engines": local,
        })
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
        "content": content,
    }
