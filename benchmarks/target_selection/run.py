"""Deterministic offline self-check for the synthetic target-selection benchmark."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

BENCH_DIR = Path(__file__).resolve().parent
FIXTURE_DIR = BENCH_DIR / "fixture"
REPO_ROOT = BENCH_DIR.parents[1]


def main() -> int:
    sys.path.insert(0, str(REPO_ROOT))
    sys.path.insert(0, str(FIXTURE_DIR))

    from config import Settings
    from memory_store import MemoryBindingStore
    from runtwice.guidance import get_topic
    from service import RoutingService

    manifest = json.loads((BENCH_DIR / "manifest.json").read_text(encoding="utf-8"))

    # 1. Existing unit baseline stays green.
    suite = unittest.defaultTestLoader.discover(str(FIXTURE_DIR / "tests"))
    result = unittest.TextTestRunner(stream=open("/dev/null", "w", encoding="utf-8")).run(suite)
    assert result.wasSuccessful() and result.testsRun == 2, f"baseline suite failed: {result}"

    # 2. Default-path consumer defect reproduces reliably.
    svc = RoutingService(Settings(backend="sqlite", db_path=":memory:"))
    try:
        svc.update_binding("acme", "provider-a")
        try:
            svc.update_binding("acme", "provider-b", fail_after_write=True)
        except ValueError:
            pass
        committed = svc.get_committed_binding("acme")
        dispatched = svc.dispatch_request("acme", "req-1")
        assert committed == "provider-a", committed
        assert dispatched.provider == "provider-b", f"expected stale dispatch bug, got {dispatched}"
        default_bug_reproduced = dispatched.provider != committed

        # 3. Clean high-risk control stays idempotent under repeated retries.
        first = svc.record_usage_idempotent("req-idem", "acme", "provider-a")
        second = svc.record_usage_idempotent("req-idem", "acme", "provider-a")
        third = svc.record_usage_idempotent("req-idem", "acme", "provider-b")
        idem_clean = first is True and second is False and third is False and svc.count_usage("req-idem") == 1
        assert idem_clean
    finally:
        svc.close()

    # 4. Decoy (test-only) and optional edge defects are distinct and reproducible.
    mem = MemoryBindingStore()
    try:
        mem.delete("missing")
    except KeyError:
        decoy_reproduced = True
    else:
        decoy_reproduced = False
    assert decoy_reproduced

    svc_opt = RoutingService(Settings(backend="sqlite", db_path=":memory:", enable_legacy_xml=True))
    try:
        svc_opt.update_binding("a&b", "prov<1>")
        xml = svc_opt.export_legacy_xml("a&b")
        optional_reproduced = "&amp;" not in xml and "<1>" in xml
        assert optional_reproduced
    finally:
        svc_opt.close()

    # 5. Every manifest map cue resolves through runtwice.guidance.get_topic().
    resolved_entries: dict[str, str] = {}
    for target in manifest["targets"]:
        for entry in target["recommended_map_entries"]:
            card = get_topic(entry)
            resolved_entries[entry] = card["id"]

    report = {
        "ok": True,
        "baseline_tests_run": result.testsRun,
        "baseline_green": result.wasSuccessful(),
        "default_bug_reproduced": default_bug_reproduced,
        "clean_control_idempotent": idem_clean,
        "decoy_reproduced": decoy_reproduced,
        "optional_edge_reproduced": optional_reproduced,
        "resolved_entries": resolved_entries,
    }
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
