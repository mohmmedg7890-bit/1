import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import unittest
from datetime import date
from decimal import Decimal

from app.core.errors import InvalidTransitionError
from app.hospitality.inventory import HotelInventory
from app.hospitality.models import Reservation, RoomUnit
from app.hospitality.reservation_service import ReservationService
from app.hospitality.reservation_state import move


class TestHotelStates(unittest.TestCase):
    def setUp(self):
        self.inv = HotelInventory()
        self.unit = self.inv.add_unit(RoomUnit(room_number="101", tenant_id="h1"))
        self.svc = ReservationService(self.inv)

    def _res(self, ci, co):
        return Reservation(tenant_id="h1", unit_id=self.unit.id, guest_name="ضيف",
                           check_in=ci, check_out=co, nightly_rate=Decimal("500"))

    def test_lifecycle(self):
        res = self.svc.create(self._res(date(2026, 10, 10), date(2026, 10, 12)), confirm=True)
        self.assertEqual(res.status.value, "confirmed")
        move(res, "in_house")
        move(res, "checked_out")
        self.assertEqual(res.status.value, "checked_out")
        with self.assertRaises(InvalidTransitionError):
            move(res, "confirmed")

    def test_overlap_blocked_back_to_back_allowed(self):
        self.svc.create(self._res(date(2026, 10, 10), date(2026, 10, 12)), confirm=True)
        with self.assertRaises(Exception):
            self.svc.create(self._res(date(2026, 10, 11), date(2026, 10, 13)), confirm=True)
        nxt = self.svc.create(self._res(date(2026, 10, 12), date(2026, 10, 13)), confirm=True)
        self.assertEqual(nxt.status.value, "confirmed")


if __name__ == "__main__":
    unittest.main()
