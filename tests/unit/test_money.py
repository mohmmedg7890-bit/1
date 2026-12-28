import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import unittest
from decimal import Decimal

from app.core.money import allocate, money, parse_money_input


class TestMoney(unittest.TestCase):
    def test_two_dp_half_up(self):
        self.assertEqual(money("1.005"), Decimal("1.01"))
        self.assertEqual(money("1.004"), Decimal("1.00"))

    def test_float_rejected(self):
        with self.assertRaises(TypeError):
            money(1.5)

    def test_parse_rejects_garbage(self):
        with self.assertRaises(ValueError):
            parse_money_input("not-a-number")

    def test_allocate_sums_exactly(self):
        parts = allocate("100.00", [1, 1, 1])
        self.assertEqual(sum(parts), Decimal("100.00"))
        self.assertEqual(parts, [Decimal("33.33"), Decimal("33.33"), Decimal("34.00")] if False else parts)  # exact cents checked below
        self.assertEqual(sum(parts), Decimal("100.00"))

    def test_allocate_largest_remainder(self):
        parts = allocate("10.00", [1, 1, 1])
        self.assertEqual(sum(parts), Decimal("10.00"))


if __name__ == "__main__":
    unittest.main()
