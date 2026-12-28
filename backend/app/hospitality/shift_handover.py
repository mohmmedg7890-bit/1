"""Shift handover checklist — handover is accepted only when complete."""
from __future__ import annotations
from dataclasses import dataclass, field

from ..core.errors import ValidationAppError
from ..core.ids import new_id

_REQUIRED = ("cash_counted", "open_folios_reviewed", "arrivals_departures_reviewed",
             "incidents_noted", "keys_counted")


@dataclass
class ShiftHandover:
    tenant_id: str
    outgoing: str
    incoming: str = ""
    checklist: dict = field(default_factory=dict)
    notes: str = ""
    id: str = field(default_factory=lambda: new_id("handover"))

    def missing_items(self) -> list[str]:
        return [item for item in _REQUIRED if not (self.checklist or {}).get(item)]

    def accept(self, incoming: str) -> bool:
        missing = self.missing_items()
        if missing:
            raise ValidationAppError(
                f"Handover incomplete, missing: {missing}",
                "التسليم غير مكتمل؛ بنود ناقصة")
        self.incoming = incoming
        return True
