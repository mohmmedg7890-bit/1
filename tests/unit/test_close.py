import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import unittest
from datetime import date

from app.accounting.models import AccountingPeriod
from app.accounting.period_close import close_period, reopen_period
from app.core.errors import InvalidTransitionError, PermissionDeniedError


def _period():
    return AccountingPeriod(tenant_id="t1", period_start=date(2026, 10, 1), period_end=date(2026, 10, 31))


class TestPeriodClose(unittest.TestCase):
    def test_close_requires_balanced_trial(self):
        with self.assertRaises(InvalidTransitionError):
            close_period(_period(), trial_balanced=False, draft_count=0, actor="maker")

    def test_close_requires_no_drafts(self):
        with self.assertRaises(InvalidTransitionError):
            close_period(_period(), trial_balanced=True, draft_count=2, actor="maker")

    def test_close_ok(self):
        period = close_period(_period(), trial_balanced=True, draft_count=0, actor="maker")
        self.assertEqual(period.status, "closed")

    def test_reopen_needs_different_actor(self):
        period = close_period(_period(), trial_balanced=True, draft_count=0, actor="maker")
        with self.assertRaises(PermissionDeniedError):
            reopen_period(period, actor="maker", reason="correction", closed_by="maker")


if __name__ == "__main__":
    unittest.main()
