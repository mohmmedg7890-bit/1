"""Availability: half-open stay intervals [check_in, check_out) + unit status.
Two stays on the same unit conflict iff a.start < b.end and b.start < a.end,
so back-to-back stays (checkout == next checkin) never clash."""
from __future__ import annotations
from datetime import date

from .models import BLOCKING_STATUSES, UnitStatus
from .reservation_state import blocks_inventory


def _d(v):
    return v if isinstance(v, date) else date.fromisoformat(str(v))


def overlaps(a_start, a_end, b_start, b_end) -> bool:
    return _d(a_start) < _d(b_end) and _d(b_start) < _d(a_end)


def unit_blocked_by_status(unit, pending_holds: bool = False) -> bool:
    status = unit.status.value if isinstance(unit.status, UnitStatus) else str(unit.status)
    return status in ("maintenance", "out_of_order")


def find_conflicts(unit_id: str, start, end, reservations: list,
                   exclude_reservation_id: str = "", pending_holds: bool = False) -> list:
    conflicts = []
    for res in reservations or []:
        if res.unit_id != unit_id or res.id == exclude_reservation_id:
            continue
        status_value = res.status.value if hasattr(res.status, "value") else str(res.status)
        if not blocks_inventory(status_value, pending_holds):
            continue
        if overlaps(start, end, res.check_in, res.check_out):
            conflicts.append(res)
    return conflicts


def available_units(units: list, reservations: list, start, end,
                    pending_holds: bool = False) -> list:
    out = []
    for unit in units or []:
        if unit_blocked_by_status(unit):
            continue
        if find_conflicts(unit.id, start, end, reservations, pending_holds=pending_holds):
            continue
        out.append(unit)
    return out
