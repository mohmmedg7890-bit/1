"""Hospitality route handlers."""
from __future__ import annotations

from ..core.money import money
from .availability import available_units
from .folios import FolioService
from .hotel_metrics import compute_metrics
from .inventory import HotelInventory
from .models import Reservation, RoomUnit
from .night_audit import run_night_audit
from .reservation_service import ReservationService

_inventory = HotelInventory()
_service = ReservationService(_inventory)
_folios = FolioService()


def _availability(ctx, payload):
    units = _inventory.units_for_tenant(str(payload.get("tenant_id", "")))
    free = available_units(units, list(_service.reservations.values()),
                           payload.get("start"), payload.get("end"))
    return {"ok": True, "available_unit_ids": [u.id for u in free]}


def _create_reservation(ctx, payload):
    unit = RoomUnit(room_number=str(payload.get("room_number", "")), tenant_id=str(payload.get("tenant_id", "")))
    # find-or-create the unit for this room number in the demo store
    try:
        unit = _inventory.get_unit(str(payload.get("tenant_id", "")), str(payload.get("unit_id", "")))
    except Exception:
        unit = _inventory.add_unit(unit)
    res = Reservation(tenant_id=str(payload.get("tenant_id", "")), unit_id=unit.id,
                      guest_name=str(payload.get("guest_name", "")),
                      check_in=payload.get("check_in"), check_out=payload.get("check_out"),
                      nightly_rate=money(payload.get("nightly_rate", 0)))
    created = _service.create(res, confirm=bool(payload.get("confirm", True)))
    return {"ok": True, "reservation_id": created.id, "status": created.status.value}


def _metrics(ctx, payload):
    result = compute_metrics(int(payload.get("rooms_total", 0)), payload.get("rooms_sold_nights", 0),
                             payload.get("room_revenue", 0), payload.get("gross_operating_profit"))
    return {"ok": True, **{k: (str(v) if hasattr(v, "quantize") else v) for k, v in result.items()}}


HANDLERS = {"availability": _availability, "create_reservation": _create_reservation, "metrics": _metrics}
