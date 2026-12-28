"""Night audit: post room charges for in-house stays (idempotent per date)."""
from __future__ import annotations
from datetime import date

from .folios import FolioService
from .models import ReservationStatus


def run_night_audit(service, folios: FolioService, tenant_id: str, business_date) -> dict:
    if isinstance(business_date, str):
        business_date = date.fromisoformat(business_date)
    posted = []
    for res in service._all(tenant_id):
        if res.status is not ReservationStatus.IN_HOUSE:
            continue
        if not (res.check_in <= business_date < res.check_out):
            continue
        key = f"night-audit:{res.id}:{business_date.isoformat()}"
        already_posted = folios.has_idempotency_key(tenant_id, key)
        charge = folios.add_charge(
            tenant_id, res, f"Room night {business_date}", res.nightly_rate,
            charge_date=business_date, kind="room_night", idempotency_key=key)
        if not already_posted:
            posted.append(charge.id)
    return {"business_date": business_date.isoformat(), "charges_posted": len(posted),
            "charge_ids": posted, "idempotent": True,
            "note": "Re-running the same business date posts nothing twice (idempotency key per stay-night)."}
