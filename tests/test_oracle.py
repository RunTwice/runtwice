import unittest

from runtwice.oracle import evaluate


class OracleTests(unittest.TestCase):
    def check(self, verdict, rule, observed):
        result = evaluate(rule, observed)
        self.assertEqual(set(result), {"verdict", "reason"})
        self.assertEqual(result["verdict"], verdict)
        self.assertIsInstance(result["reason"], str)
        self.assertTrue(result["reason"].strip())

    def test_exact_nested_types_and_order(self):
        rule = {"kind": "exact", "expected": {"a": [1, "2"], "b": None}}
        self.check("pass", rule, {"b": None, "a": [1, "2"]})
        for items in ([True, "2"], [1.0, "2"], ["2", 1], [1, 2]):
            self.check("fail", rule, {"a": items, "b": None})
        self.check("fail", rule, {"a": [1, "2"]})
        self.check("pass", {"kind": "exact", "expected": None}, None)

    def test_bag_counts_and_nested_order(self):
        item = {"a": [1, 2], "b": None}
        rule = {"kind": "bag", "expected": [item, True, 1, 1]}
        self.check("pass", rule, [1, True, {"b": None, "a": [1, 2]}, 1])
        for tail in ([True, 1], [True, True, 1], [True, 1, 1.0]):
            self.check("fail", rule, [item, *tail])
        self.check("fail", rule, [{"a": [2, 1], "b": None}, True, 1, 1])
        self.check("pass", {"kind": "bag", "expected": []}, [])

    def test_near_inclusive_and_zero(self):
        rule = {"kind": "near", "expected": -2, "abs_tol": 0.25}
        for value in (-2.25, -2, -1.75):
            self.check("pass", rule, value)
        self.check("fail", rule, -1.749)
        self.check("pass", dict(rule, abs_tol=0), -2.0)
        self.check("fail", dict(rule, abs_tol=0), -2.001)

    def test_near_avoids_float_rounding_and_overflow(self):
        rule = {"kind": "near", "expected": 1.0, "abs_tol": 1}
        self.check("fail", rule, -1e-20)
        self.check("fail", rule, 10**400)
        self.check("fail", dict(rule, expected=2**53 + 1, abs_tol=0), float(2**53))

    def test_wrong_observed_type_is_a_verdict(self):
        for value in (None, False, "0", {}):
            self.check("fail", {"kind": "near", "expected": 0, "abs_tol": 0}, value)
            self.check("fail", {"kind": "bag", "expected": []}, value)

    def test_malformed_rules(self):
        near = {"kind": "near", "expected": 1, "abs_tol": 0}
        rules = [None, [], {}, {"kind": []}, {"kind": "exact"},
                 {"kind": "other", "expected": 1}, dict(near, kind="exact"),
                 {"kind": "bag", "expected": {}}, dict(near, extra=0),
                 {"kind": "near", "expected": 0}, dict(near, expected=True)]
        for value in (-1, False, "1", None, float("nan"), float("inf")):
            rules.append(dict(near, abs_tol=value))
        for rule in rules:
            with self.subTest(rule=rule), self.assertRaises(ValueError):
                evaluate(rule, None)

    def test_invalid_data_even_inside_wrong_type(self):
        cycle = []
        cycle.append(cycle)
        for value in (cycle, (), {1: "a"}, float("inf"), float("-inf"), float("nan")):
            with self.assertRaises(ValueError):
                evaluate({"kind": "bag", "expected": []}, {"x": [value]})
            with self.assertRaises(ValueError):
                evaluate({"kind": "exact", "expected": [value]}, None)
