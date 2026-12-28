"""Group bookings: all-or-nothing across units (validate-all, then create)."""
from __future__ import annotations

from .models import Reservation


def create_group(service, tenant_id: str, requests: list[dict]) -> list[Reservation]:
    """requests: dicts for ReservationService.create. If any unit is
    unavailable, NOTHING is created (atomicity is the feature)."""
    created = []
    try:
        for req in requests:
            reservation = Reservation(
                tenant_id=tenant_id, unit_id=req["unit_id"], guest_name=req.get("guest_name", "Group"),
                check_in=req["check_in"], check_out=req["check_out"],
                nightly_rate=req.get("nightly_rate", 0), guests=req.get("guests", 1),
                source=req.get("source", "direct"), reference=req.get("reference", ""))
            created.append(service.create(reservation, confirm=req.get("confirm", True)))
    except Exception:
        for res in created:  # rollback: remove partially created reservations
            service.reservations.pop((tenant_id, res.id), None)
        raise
    return created
