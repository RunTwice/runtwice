import unittest

from pricing import apply_vip_discount


class StrongPricingTests(unittest.TestCase):
    def test_boundary_at_100(self):
        self.assertEqual(apply_vip_discount(100), 90)
        self.assertEqual(apply_vip_discount(99), 99)
        self.assertEqual(apply_vip_discount(200), 180)
