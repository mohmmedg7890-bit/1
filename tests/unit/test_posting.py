import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import unittest
from datetime import date
from decimal import Decimal

from app.accounting.models import JournalEntry, JournalLine
from app.accounting.posting import PostingService
from app.core.errors import ValidationAppError


def _entry(source_key="k1", debit="1000", credit="1000"):
    return JournalEntry(
        tenant_id="t1", entry_date=date(2026, 10, 5), source_key=source_key,
        lines=[JournalLine(account_code="1100", debit=Decimal(debit)),
               JournalLine(account_code="4100", credit=Decimal(credit))])


class TestPosting(unittest.TestCase):
    def setUp(self):
        self.svc = PostingService()

    def test_balanced_post(self):
        entry = self.svc.post_new(_entry())
        self.assertEqual(entry.status, "posted")

    def test_unbalanced_rejected(self):
        with self.assertRaises(ValidationAppError):
            self.svc.create_draft(_entry(credit="999"))

    def test_source_key_idempotent(self):
        first = self.svc.post_new(_entry())
        second = self.svc.post_new(_entry())
        self.assertIs(first, second)
        self.assertEqual(len(self.svc.posted_entries("t1")), 1)

    def test_both_sides_line_rejected(self):
        with self.assertRaises(ValueError):
            JournalLine(account_code="1100", debit=Decimal("5"), credit=Decimal("5"))


if __name__ == "__main__":
    unittest.main()
