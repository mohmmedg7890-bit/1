"""Guest registry with data minimisation: store only what operations need."""
from __future__ import annotations
from dataclasses import dataclass, field

from ..core.ids import new_id


@dataclass
class GuestRecord:
    tenant_id: str
    full_name: str
    id_type: str = ""          # national_id|passport|iqama|other
    id_number_masked: str = "" # store masked/display form, full doc stays in source system
    nationality: str = ""
    phone_masked: str = ""
    id: str = field(default_factory=lambda: new_id("guest"))

    @staticmethod
    def mask_identifier(value: str) -> str:
        value = str(value or "")
        return (value[:2] + "***" + value[-2:]) if len(value) > 4 else "***"
