"""Seed synthetic (never production) demo data for local development."""
import os
import sys
from datetime import date
from decimal import Decimal

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from app.hospitality.inventory import HotelInventory
from app.hospitality.models import Reservation, RoomUnit
from app.hospitality.reservation_service import ReservationService


def main() -> dict:
    inv = HotelInventory()
    svc = ReservationService(inv)
    unit = inv.add_unit(RoomUnit(room_number="101", tenant_id="demo"))
    res = svc.create(Reservation(tenant_id="demo", unit_id=unit.id, guest_name="ضيف تجريبي",
                                 check_in=date(2026, 10, 10), check_out=date(2026, 10, 12),
                                 nightly_rate=Decimal("500")), confirm=True)
    return {"tenant": "demo", "unit": unit.room_number, "reservation": res.id, "status": res.status.value}


if __name__ == "__main__":
    print(main())
