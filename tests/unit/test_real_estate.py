import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import unittest
from datetime import date
from decimal import Decimal

from app.core.errors import ConflictError
from app.real_estate.lease_management import LeaseService
from app.real_estate.models import Lease
from app.real_estate.rent_schedule import generate_schedule


class TestRealEstate(unittest.TestCase):
    def test_overlap_lease_blocked(self):
        svc = LeaseService()
        svc.create(Lease(tenant_id="r1", property_id="p1", unit_id="u1", tenant_name="أ",
                         start_date=date(2026, 1, 1), end_date=date(2027, 12, 31),
                         monthly_rent=Decimal("3000")))
        with self.assertRaises(ConflictError):
            svc.create(Lease(tenant_id="r1", property_id="p1", unit_id="u1", tenant_name="ب",
                             start_date=date(2026, 6, 1), end_date=date(2027, 1, 1),
                             monthly_rent=Decimal("100")))

    def test_escalation_schedule(self):
        lease = Lease(tenant_id="r1", property_id="p1", unit_id="u1", tenant_name="أ",
                      start_date=date(2026, 1, 1), end_date=date(2027, 12, 31),
                      monthly_rent=Decimal("3000"), annual_escalation_pct=Decimal("5"))
        schedule = generate_schedule(lease, up_to_months=13)
        self.assertEqual(len(schedule), 13)
        self.assertEqual(schedule[12].amount, Decimal("3150.00"))


if __name__ == "__main__":
    unittest.main()
