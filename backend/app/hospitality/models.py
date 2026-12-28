"""Hotel inventory and reservation models."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import Enum

from ..core.ids import new_id
from ..core.money import ZERO, money


class UnitStatus(str, Enum):
    AVAILABLE = "available"
    OCCUPIED = "occupied"
    DIRTY = "dirty"
    CLEANING = "cleaning"
    INSPECTED = "inspected"
    MAINTENANCE = "maintenance"
    OUT_OF_ORDER = "out_of_order"


class ReservationStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    IN_HOUSE = "in_house"
    CHECKED_OUT = "checked_out"
    CANCELLED = "cancelled"
    NO_SHOW = "no_show"


BLOCKING_STATUSES = {ReservationStatus.CONFIRMED.value, ReservationStatus.IN_HOUSE.value}


@dataclass
class RoomType:
    name: str
    tenant_id: str = ""
    capacity: int = 2
    base_rate: Decimal = ZERO
    id: str = field(default_factory=lambda: new_id("rtype"))

    def __post_init__(self):
        self.base_rate = money(self.base_rate)


@dataclass
class RoomUnit:
    room_number: str
    room_type_id: str = ""
    tenant_id: str = ""
    status: UnitStatus = UnitStatus.AVAILABLE
    max_guests: int = 2
    id: str = field(default_factory=lambda: new_id("unit"))

    def __post_init__(self):
        if isinstance(self.status, str):
            self.status = UnitStatus(self.status)


@dataclass
class Reservation:
    tenant_id: str
    unit_id: str
    guest_name: str
    check_in: date
    check_out: date
    nightly_rate: Decimal = ZERO
    status: ReservationStatus = ReservationStatus.PENDING
    guests: int = 1
    source: str = "direct"        # direct|booking|agoda|almosafer|almatar|phone
    reference: str = ""
    id: str = field(default_factory=lambda: new_id("res"))

    def __post_init__(self):
        self.nightly_rate = money(self.nightly_rate)
        if isinstance(self.status, str):
            self.status = ReservationStatus(self.status)
        if self.check_out <= self.check_in:
            raise ValueError("check_out must be after check_in")

    @property
    def nights(self) -> int:
        return (self.check_out - self.check_in).days

    @property
    def room_total(self) -> Decimal:
        return money(self.nightly_rate * self.nights)


@dataclass
class FolioCharge:
    reservation_id: str
    description: str
    amount: Decimal
    charge_date: object = None
    kind: str = "extra"          # room|extra|fnb|fee|adjustment
    idempotency_key: str = ""
    id: str = field(default_factory=lambda: new_id("charge"))

    def __post_init__(self):
        self.amount = money(self.amount)


@dataclass
class HousekeepingTask:
    tenant_id: str
    unit_id: str
    status: str = "pending"      # pending|in_progress|done|inspected
    assigned_to: str = ""
    id: str = field(default_factory=lambda: new_id("hk"))


@dataclass
class MaintenanceRequest:
    tenant_id: str
    unit_id: str
    title: str
    status: str = "open"         # open|in_progress|resolved|cancelled
    blocks_unit: bool = False
    priority: str = "normal"
    id: str = field(default_factory=lambda: new_id("maint"))
