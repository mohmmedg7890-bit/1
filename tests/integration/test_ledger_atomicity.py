import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

"""Posting atomicity: a failed post leaves no partial entry behind."""
import unittest
from datetime import date
from decimal import Decimal

from app.accounting.models import JournalEntry, JournalLine
from app.accounting.posting import PostingService
from app.accounting.trial_balance import build_trial_balance
from app.core.errors import ValidationAppError


class TestLedgerAtomicity(unittest.TestCase):
    def test_failed_post_not_in_trial_balance(self):
        svc = PostingService()
        bad = JournalEntry(tenant_id="t1", entry_date=date(2026, 10, 5),
                           lines=[JournalLine(account_code="1100", debit=Decimal("100")),
                                  JournalLine(account_code="4100", credit=Decimal("90"))])
        with self.assertRaises(ValidationAppError):
            svc.post_new(bad)
        self.assertEqual(svc.posted_entries("t1"), [])
        tb = build_trial_balance(svc.posted_entries("t1"))
        self.assertTrue(tb["balanced"])


if __name__ == "__main__":
    unittest.main()
