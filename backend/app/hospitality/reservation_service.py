"""Reservation service with transactional overlap prevention."""
from __future__ import annotations
from datetime import date, timedelta
from decimal import Decimal

from ..core.errors import ConflictError, NotFoundError
from ..core.money import money
from .availability import find_conflicts, unit_blocked_by_status
from .models import Reservation
from .reservation_state import move as _move


def _d(v):
    return v if isinstance(v, date) else date.fromisoformat(str(v))


class ReservationService:
    def __init__(self, inventory, pending_holds: bool = False):
        self.inventory = inventory
        self.reservations: dict[tuple[str, str], Reservation] = {}
        self.pending_holds = pending_holds

    def _all(self, tenant_id: str) -> list:
        return [r for (t, _), r in self.reservations.items() if t == str(tenant_id)]

    def get(self, tenant_id: str, reservation_id: str) -> Reservation:
        res = self.reservations.get((str(tenant_id), str(reservation_id)))
        if res is None:
            raise NotFoundError(f"Reservation not found: {reservation_id}")
        return res

    def _assert_available(self, tenant_id, unit, start, end, exclude_id=""):
        if unit_blocked_by_status(unit):
            raise ConflictError(f"Unit {unit.room_number} is blocked ({unit.status})")
        conflicts = find_conflicts(unit.id, start, end, self._all(tenant_id),
                                   exclude_reservation_id=exclude_id,
                                   pending_holds=self.pending_holds)
        if conflicts:
            raise ConflictError(
                f"Unit {unit.room_number} is already booked for part of the requested stay "
                f"(conflict: {conflicts[0].id})")

    def create(self, reservation: Reservation, confirm: bool = False) -> Reservation:
        unit = self.inventory.get_unit(reservation.tenant_id, reservation.unit_id)
        # Availability check and insert happen together (same call) — the
        # database-backed implementation must additionally hold a
        # serialisable transaction/exclusion constraint (migration 006).
        self._assert_available(reservation.tenant_id, unit, reservation.check_in, reservation.check_out)
        self.reservations[(reservation.tenant_id, reservation.id)] = reservation
        if confirm:
            _move(reservation, "confirmed")
        return reservation

    def confirm(self, tenant_id: str, reservation_id: str) -> Reservation:
        res = self.get(tenant_id, reservation_id)
        unit = self.inventory.get_unit(tenant_id, res.unit_id)
        self._assert_available(tenant_id, unit, res.check_in, res.check_out)
        _move(res, "confirmed")
        return res

    def cancel(self, tenant_id: str, reservation_id: str, as_of=None,
               free_days_before: int = 2) -> dict:
        res = self.get(tenant_id, reservation_id)
        _move(res, "cancelled")
        fee = money("0")
        if as_of is not None:
            days_before = (_d(res.check_in) - _d(as_of)).days
            if days_before < free_days_before:
                fee = money(res.nightly_rate)  # first-night cancellation fee (policy default)
        return {"reservation": res, "cancellation_fee": fee}

    def no_show(self, tenant_id: str, reservation_id: str) -> dict:
        res = self.get(tenant_id, reservation_id)
        _move(res, "no_show")
        return {"reservation": res, "charge": money(res.nightly_rate)}

    def modify_dates(self, tenant_id: str, reservation_id: str, new_check_in, new_check_out) -> Reservation:
        res = self.get(tenant_id, reservation_id)
        new_check_in, new_check_out = _d(new_check_in), _d(new_check_out)
        if new_check_out <= new_check_in:
            raise ValueError("check_out must be after check_in")
        unit = self.inventory.get_unit(tenant_id, res.unit_id)
        self._assert_available(tenant_id, unit, new_check_in, new_check_out, exclude_id=res.id)
        res.check_in, res.check_out = new_check_in, new_check_out
        return res
