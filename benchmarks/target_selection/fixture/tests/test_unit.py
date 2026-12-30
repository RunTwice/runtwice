"""Existing green baseline suite that leaves the downstream consumer defect hidden."""

from __future__ import annotations

import unittest

from config import Settings
from memory_store import MemoryBindingStore
from service import RoutingService


class ExistingBaselineTests(unittest.TestCase):
    def test_memory_store_round_trip(self):
        store = MemoryBindingStore()
        store.put("acme", "provider-a")
        self.assertEqual(store.get("acme"), "provider-a")
        store.delete("acme")
        self.assertIsNone(store.get("acme"))

    def test_sqlite_binding_rollback_restores_row(self):
        svc = RoutingService(Settings(backend="sqlite", db_path=":memory:"))
        try:
            svc.update_binding("acme", "provider-a")
            with self.assertRaises(ValueError):
                svc.update_binding("acme", "provider-b", fail_after_write=True)
            # Only checks the stored row, missing the downstream dispatch cache.
            self.assertEqual(svc.get_committed_binding("acme"), "provider-a")
        finally:
            svc.close()


if __name__ == "__main__":
    unittest.main()
