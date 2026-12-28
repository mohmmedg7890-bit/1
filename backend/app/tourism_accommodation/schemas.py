"""Tourism contracts."""
from __future__ import annotations
from dataclasses import dataclass


@dataclass
class FacilityInput:
    name: str
    category: str = ""
    total_units: int = 0

    def validate(self) -> list[str]:
        errors = []
        if not self.name:
            errors.append("name required")
        if self.total_units < 0:
            errors.append("total_units cannot be negative")
        return errors
