"""Portfolio scale probe: synthetic multi-tenant data, timing only.

Generates synthetic reservations/leases for N tenants and measures the
in-memory services. No production data is ever used here."""
import os
import sys
import time
from datetime import date, timedelta
from decimal import Decimal

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))

from app.hospitality.inventory import HotelInventory
from app.hospitality.models import Reservation, RoomUnit
from app.hospitality.reservation_service import ReservationService


def main(tenants: int = 10, units_per_tenant: int = 20) -> dict:
    started = time.time()
    total = 0
    for t in range(tenants):
        inv = HotelInventory()
        svc = ReservationService(inv)
        tenant = f"perf-{t}"
        for u in range(units_per_tenant):
            unit = inv.add_unit(RoomUnit(room_number=str(100 + u), tenant_id=tenant))
            svc.create(Reservation(tenant_id=tenant, unit_id=unit.id, guest_name="Synthetic",
                                   check_in=date(2026, 10, 10),
                                   check_out=date(2026, 10, 12),
                                   nightly_rate=Decimal("500")), confirm=True)
            total += 1
    elapsed = time.time() - started
    result = {"tenants": tenants, "reservations": total, "elapsed_s": round(elapsed, 3)}
    print(result)
    return result


if __name__ == "__main__":
    if os.environ.get("RUN_PERF") == "1":
        main()
    else:
        print("Set RUN_PERF=1 to execute the synthetic scale probe.")
