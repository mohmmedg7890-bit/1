"""Real-estate contracts."""
from __future__ import annotations
from dataclasses import dataclass


@dataclass
class LeaseInput:
    unit_id: str
    tenant_name: str
    start_date: object
    end_date: object
    monthly_rent: str = "0"

    def validate(self) -> list[str]:
        errors = []
        if not self.unit_id:
            errors.append("unit_id required")
        if not self.tenant_name:
            errors.append("tenant_name required")
        if self.start_date is None or self.end_date is None:
            errors.append("lease dates required")
        elif str(self.end_date) <= str(self.start_date):
            errors.append("end_date must be after start_date")
        return errors
