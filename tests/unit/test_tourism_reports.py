import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import unittest

from app.tourism_accommodation.models import TourismRecord
from app.tourism_accommodation.regulatory_reports import build_monitoring_report


class TestTourismReports(unittest.TestCase):
    def test_unverified_template_labelled(self):
        records = [TourismRecord(facility_id="f1", month="2026-09",
                                 accommodation_revenue="50000", other_revenue="5000",
                                 guest_nights=120, available_unit_nights=300)]
        report = build_monitoring_report(records)
        self.assertEqual(report["template_status"], "needs_verification")
        self.assertEqual(report["status_ar"], "يحتاج تحققاً")

    def test_verified_template_labelled(self):
        records = [TourismRecord(facility_id="f1", month="2026-09",
                                 accommodation_revenue="50000", guest_nights=120,
                                 available_unit_nights=300)]
        report = build_monitoring_report(records, template_version="2026.1", template_verified=True)
        self.assertEqual(report["template_status"], "verified")


if __name__ == "__main__":
    unittest.main()
