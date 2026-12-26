import unittest

from pricing import apply_vip_discount


class WeakPricingTests(unittest.TestCase):
    def test_happy_path_only(self):
        self.assertEqual(apply_vip_discount(200), 180)
        self.assertEqual(apply_vip_discount(50), 50)
