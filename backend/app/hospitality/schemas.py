"""Hospitality contracts."""
from __future__ import annotations
from dataclasses import dataclass


@dataclass
class ReservationInput:
    unit_id: str
    guest_name: str
    check_in: object
    check_out: object
    nightly_rate: str = "0"
    guests: int = 1

    def validate(self) -> list[str]:
        errors = []
        if not self.unit_id:
            errors.append("unit_id required")
        if not self.guest_name:
            errors.append("guest_name required")
        if self.check_in is None or self.check_out is None:
            errors.append("check_in/check_out required")
        elif str(self.check_out) <= str(self.check_in):
            errors.append("check_out must be after check_in")
        if self.guests < 1:
            errors.append("guests must be >= 1")
        return errors
