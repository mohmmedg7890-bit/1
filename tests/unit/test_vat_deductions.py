import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import unittest
from datetime import date
from decimal import Decimal

from abu_ali_tax import calculate_tax_period
from abu_ali_tax.models import Direction, Invoice


def _inv(ref, direction, vat, vat_no="310055501200003", net="10000"):
    return Invoice(ref, direction, date(2026, 10, 5), counterparty_vat_number=vat_no,
                   net_amount=Decimal(net), vat_amount=Decimal(vat), tax_code="STD15")


class TestVatDeductions(unittest.TestCase):
    def test_net_due(self):
        result = calculate_tax_period(
            [_inv("S1", Direction.SALES, "1500"), _inv("P1", Direction.PURCHASES, "750")],
            date(2026, 10, 1), date(2026, 10, 31))
        self.assertEqual(result.net_vat_due, Decimal("750.00"))

    def test_input_without_valid_vat_number_excluded(self):
        result = calculate_tax_period(
            [_inv("S1", Direction.SALES, "1500"),
             _inv("P1", Direction.PURCHASES, "750", vat_no="123")],
            date(2026, 10, 1), date(2026, 10, 31))
        self.assertEqual(result.deductible_input_vat, Decimal("0.00"))
        self.assertEqual(result.net_vat_due, Decimal("1500.00"))

    def test_credit_balance_when_input_exceeds_output(self):
        result = calculate_tax_period(
            [_inv("S1", Direction.SALES, "150"), _inv("P1", Direction.PURCHASES, "750")],
            date(2026, 10, 1), date(2026, 10, 31))
        self.assertLess(result.net_vat_due, 0)


if __name__ == "__main__":
    unittest.main()
