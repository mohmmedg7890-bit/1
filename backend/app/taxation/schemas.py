"""Taxation contracts."""
from __future__ import annotations
from dataclasses import dataclass


@dataclass
class PeriodRequest:
    taxpayer_id: str
    period_start: object
    period_end: object
    frequency: str = "monthly"

    def validate(self) -> list[str]:
        errors = []
        if not self.taxpayer_id:
            errors.append("taxpayer_id required")
        if self.period_start is None or self.period_end is None:
            errors.append("period start/end required")
        elif str(self.period_end) < str(self.period_start):
            errors.append("period_end before period_start")
        if self.frequency not in ("monthly", "quarterly"):
            errors.append("frequency must be monthly or quarterly")
        return errors
