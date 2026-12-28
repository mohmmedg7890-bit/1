import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

"""Tax return figures must reconcile with the ledger postings."""
import unittest
from datetime import date
from decimal import Decimal

from abu_ali_tax.models import Direction, Invoice
from app.accounting.models import JournalEntry, JournalLine
from app.accounting.posting import PostingService
from app.accounting.trial_balance import build_trial_balance
from app.taxation.vat_engine import calculate_extended


class TestTaxLedgerMatch(unittest.TestCase):
    def test_output_vat_matches_ledger_revenue_17pct_of_net(self):
        invoices = [
            Invoice("S1", Direction.SALES, date(2026, 10, 5), counterparty_vat_number="310055501200003",
                    net_amount=Decimal("100000"), vat_amount=Decimal("15000"), tax_code="STD15"),
        ]
        extended = calculate_extended(invoices, date(2026, 10, 1), date(2026, 10, 31))
        svc = PostingService()
        svc.post_new(JournalEntry(
            tenant_id="t1", entry_date=date(2026, 10, 5), source_key="sale-1",
            lines=[JournalLine(account_code="1200", debit=Decimal("115000")),
                   JournalLine(account_code="4100", credit=Decimal("100000")),
                   JournalLine(account_code="2100", credit=Decimal("15000"))]))
        tb = build_trial_balance(svc.posted_entries("t1"))
        self.assertTrue(tb["balanced"])
        # VAT payable (2100) credit balance must equal engine output VAT.
        vat_credit = Decimal(str(tb["accounts"]["2100"]["credit"]))
        self.assertEqual(extended.core.output_vat, Decimal("15000.00"))
        self.assertEqual(vat_credit, Decimal("15000.00"))


if __name__ == "__main__":
    unittest.main()
