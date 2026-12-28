import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

"""Tourism monthly close: records reconcile to the ledger revenue figure."""
import unittest
from decimal import Decimal

from app.tourism_accommodation.models import TourismRecord
from app.tourism_accommodation.monthly_closing import MonthlyClosing
from app.tourism_accommodation.tourism_reconciliation import reconcile


class TestTourismClose(unittest.TestCase):
    def test_close_steps_and_reconciliation(self):
        records = [TourismRecord(facility_id="f1", month="2026-09",
                                 accommodation_revenue="50000", other_revenue="2000",
                                 guest_nights=120, available_unit_nights=300)]
        result = reconcile(records, "50000")
        self.assertTrue(result["matched"])
        closing = MonthlyClosing(facility_id="f1", month="2026-09", steps={
            "records_collected": True, "ledger_reconciled": True, "fees_evaluated": True,
            "classification_evidence_complete": True, "reports_generated": True})
        self.assertTrue(closing.is_complete())


if __name__ == "__main__":
    unittest.main()
