import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import unittest
from datetime import date
from decimal import Decimal

from app.billing.credit_debit_notes import CreditDebitNoteService
from app.billing.invoice_service import BillingService
from app.billing.models import BillingInvoice, InvoiceLine
from app.core.errors import ValidationAppError


def _invoice():
    return BillingInvoice(
        tenant_id="t1", customer_name="عميل", customer_vat="310055501200003",
        lines=[InvoiceLine(description="خدمة", quantity=Decimal("1"), unit_price=Decimal("10000"))])


class TestInvoiceCorrections(unittest.TestCase):
    def test_credit_note_cannot_exceed_original(self):
        billing = BillingService()
        original = billing.issue("t1", billing.create_draft(_invoice()).id, date(2026, 10, 5))
        notes = CreditDebitNoteService(billing)
        ok = notes.create_note(
            original, "credit_note",
            [InvoiceLine(description="تصحيح", quantity=Decimal("1"), unit_price=Decimal("1000"))],
            issue_date=date(2026, 10, 6))
        self.assertEqual(ok.status, "issued")
        with self.assertRaises(ValidationAppError):
            notes.create_note(
                original, "credit_note",
                [InvoiceLine(description="زيادة", quantity=Decimal("1"), unit_price=Decimal("999999"))],
                issue_date=date(2026, 10, 7))

    def test_issued_invoice_immutable(self):
        billing = BillingService()
        original = billing.issue("t1", billing.create_draft(_invoice()).id, date(2026, 10, 5))
        with self.assertRaises(Exception):
            billing.update_draft("t1", original.id, customer_name="تغيير ممنوع")


if __name__ == "__main__":
    unittest.main()
