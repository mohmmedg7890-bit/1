import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

"""Concurrent double-booking prevention against the reservation service."""
import threading
import unittest
from datetime import date
from decimal import Decimal

from app.hospitality.inventory import HotelInventory
from app.hospitality.models import Reservation, RoomUnit
from app.hospitality.reservation_service import ReservationService


class TestBookingConcurrency(unittest.TestCase):
    def test_only_one_of_many_overlapping_succeeds(self):
        inv = HotelInventory()
        unit = inv.add_unit(RoomUnit(room_number="101", tenant_id="h1"))
        svc = ReservationService(inv)
        results = []
        lock = threading.Lock()

        def attempt(i):
            try:
                svc.create(Reservation(tenant_id="h1", unit_id=unit.id, guest_name=f"G{i}",
                                       check_in=date(2026, 10, 10), check_out=date(2026, 10, 12),
                                       nightly_rate=Decimal("500")), confirm=True)
                with lock:
                    results.append("ok")
            except Exception:
                with lock:
                    results.append("blocked")

        threads = [threading.Thread(target=attempt, args=(i,)) for i in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(results.count("ok"), 1)
        self.assertEqual(results.count("blocked"), 7)


if __name__ == "__main__":
    unittest.main()
