import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

"""Cross-tenant isolation: one tenant can never read another's records."""
import unittest
from datetime import date
from decimal import Decimal

from app.core.errors import NotFoundError
from app.hospitality.inventory import HotelInventory
from app.hospitality.models import RoomUnit
from app.hospitality.reservation_service import ReservationService


class TestCrossTenant(unittest.TestCase):
    def test_reservation_invisible_to_other_tenant(self):
        inv = HotelInventory()
        unit = inv.add_unit(RoomUnit(room_number="101", tenant_id="tenant-a"))
        svc = ReservationService(inv)
        from app.hospitality.models import Reservation
        res = svc.create(Reservation(tenant_id="tenant-a", unit_id=unit.id, guest_name="ضيف",
                                     check_in=date(2026, 10, 10), check_out=date(2026, 10, 12),
                                     nightly_rate=Decimal("500")), confirm=True)
        with self.assertRaises(NotFoundError):
            svc.get("tenant-b", res.id)
        with self.assertRaises(NotFoundError):
            inv.get_unit("tenant-b", unit.id)


if __name__ == "__main__":
    unittest.main()
