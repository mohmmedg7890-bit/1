import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import unittest
from datetime import date
from decimal import Decimal

from abu_ali_tax.models import Direction, Invoice
from app.taxation.return_generator import generate_return
from app.taxation.vat_engine import calculate_extended


class TestVatReturns(unittest.TestCase):
    def test_return_lines_from_extended_calc(self):
        invoices = [
            Invoice("S1", Direction.SALES, date(2026, 10, 5), counterparty_vat_number="310055501200003",
                    net_amount=Decimal("100000"), vat_amount=Decimal("15000"), tax_code="STD15"),
            Invoice("P1", Direction.PURCHASES, date(2026, 10, 6), counterparty_vat_number="310055501200003",
                    net_amount=Decimal("80000"), vat_amount=Decimal("12000"), tax_code="STD15"),
        ]
        extended = calculate_extended(invoices, date(2026, 10, 1), date(2026, 10, 31))
        ret = generate_return("taxpayer-1", "2026-10", extended)
        self.assertEqual(ret.status, "draft")
        self.assertEqual(ret.net_vat_due, Decimal("3000.00"))
        self.assertEqual(ret.lines["net_vat_due"], "3000.00")


if __name__ == "__main__":
    unittest.main()
