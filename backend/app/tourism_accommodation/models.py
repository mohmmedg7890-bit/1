"""Facilities, licences, classification criteria, accommodation contracts."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from ..core.ids import new_id
from ..core.money import ZERO, money


@dataclass
class Facility:
    name: str
    category: str = ""              # hotel|serviced_apartments|chalet|...
    tenant_id: str = ""
    total_units: int = 0
    beds: int = 0
    city: str = ""
    id: str = field(default_factory=lambda: new_id("facility"))


@dataclass
class LicenceDocument:
    facility_id: str
    licence_type: str
    expiry_date: date | None = None
    reference: str = ""
    id: str = field(default_factory=lambda: new_id("licence"))

    def __post_init__(self):
        if isinstance(self.expiry_date, str):
            self.expiry_date = date.fromisoformat(self.expiry_date)


@dataclass
class ClassificationCriterion:
    name: str
    max_points: Decimal
    points_awarded: Decimal = ZERO
    evidence_refs: list = field(default_factory=list)

    def __post_init__(self):
        self.max_points = money(self.max_points)
        self.points_awarded = money(self.points_awarded)


@dataclass
class AccommodationContract:
    facility_id: str
    tenant_id: str
    guest_ref: str = ""             # minimised reference, not a national identifier
    reservation_ref: str = ""
    check_in: date | None = None
    check_out: date | None = None
    id: str = field(default_factory=lambda: new_id("acc"))

    def __post_init__(self):
        for attr in ("check_in", "check_out"):
            value = getattr(self, attr)
            if isinstance(value, str):
                setattr(self, attr, date.fromisoformat(value))

    @property
    def nights(self) -> int:
        if self.check_in and self.check_out:
            return max(0, (self.check_out - self.check_in).days)
        return 0


@dataclass
class TourismRecord:
    facility_id: str
    month: str                      # YYYY-MM
    accommodation_revenue: Decimal = ZERO
    other_revenue: Decimal = ZERO
    guest_nights: int = 0
    available_unit_nights: int = 0
    id: str = field(default_factory=lambda: new_id("tourism"))

    def __post_init__(self):
        self.accommodation_revenue = money(self.accommodation_revenue)
        self.other_revenue = money(self.other_revenue)
