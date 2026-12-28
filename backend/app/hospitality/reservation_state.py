"""Reservation lifecycle (spec rule 5): PENDING -> CONFIRMED -> IN_HOUSE ->
CHECKED_OUT, with CANCELLED/NO_SHOW branches per policy."""
from __future__ import annotations

from ..core.state_machine import StateMachine
from .models import ReservationStatus

MACHINE = StateMachine({
    "pending": {"confirmed", "cancelled"},
    "confirmed": {"in_house", "cancelled", "no_show"},
    "in_house": {"checked_out"},
    "checked_out": set(),
    "cancelled": set(),
    "no_show": set(),
}, initial="pending")


def blocks_inventory(status, pending_holds: bool = False) -> bool:
    """Not every status holds inventory: CONFIRMED/IN_HOUSE always do;
    PENDING holds only when the property's policy enables tentative holds."""
    value = status.value if isinstance(status, ReservationStatus) else str(status)
    if value in ("confirmed", "in_house"):
        return True
    if value == "pending" and pending_holds:
        return True
    return False


def move(reservation, target) -> ReservationStatus:
    target_value = target.value if isinstance(target, ReservationStatus) else str(target)
    MACHINE.move(reservation, target_value, field="status")
    if isinstance(reservation.status, str):
        reservation.status = ReservationStatus(reservation.status)
    return reservation.status
