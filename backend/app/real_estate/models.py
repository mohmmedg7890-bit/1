"""Properties, units, leases, charges and deposits."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from ..core.ids import new_id
from ..core.money import ZERO, money


@dataclass
class Property:
    name: str
    tenant_id: str = ""
    owner_name: str = ""
    kind: str = "building"       # building|land|complex
    id: str = field(default_factory=lambda: new_id("prop"))


@dataclass
class PropertyUnit:
    property_id: str
    unit_code: str
    tenant_id: str = ""
    monthly_rent: Decimal = ZERO
    area_sqm: Decimal = ZERO
    id: str = field(default_factory=lambda: new_id("punit"))

    def __post_init__(self):
        self.monthly_rent = money(self.monthly_rent)
        self.area_sqm = Decimal(str(self.area_sqm))


@dataclass
class Lease:
    tenant_id: str
    property_id: str
    unit_id: str
    tenant_name: str
    start_date: date
    end_date: date
    monthly_rent: Decimal
    status: str = "active"       # active|terminated|expired|draft
    annual_escalation_pct: Decimal = Decimal("0")
    id: str = field(default_factory=lambda: new_id("lease"))

    def __post_init__(self):
        self.monthly_rent = money(self.monthly_rent)
        self.annual_escalation_pct = Decimal(str(self.annual_escalation_pct))
        if isinstance(self.start_date, str):
            self.start_date = date.fromisoformat(self.start_date)
        if isinstance(self.end_date, str):
            self.end_date = date.fromisoformat(self.end_date)
        if self.end_date <= self.start_date:
            raise ValueError("Lease end_date must be after start_date")


@dataclass
class RentCharge:
    lease_id: str
    tenant_id: str
    due_date: date
    amount: Decimal
    paid_amount: Decimal = ZERO
    kind: str = "rent"           # rent|service_charge|other
    id: str = field(default_factory=lambda: new_id("charge"))

    def __post_init__(self):
        self.amount = money(self.amount)
        self.paid_amount = money(self.paid_amount)

    @property
    def open_amount(self) -> Decimal:
        return money(self.amount - self.paid_amount)


@dataclass
class Deposit:
    tenant_id: str
    lease_id: str
    held_amount: Decimal
    applied_amount: Decimal = ZERO
    refunded_amount: Decimal = ZERO
    id: str = field(default_factory=lambda: new_id("deposit"))

    def __post_init__(self):
        self.held_amount = money(self.held_amount)
        self.applied_amount = money(self.applied_amount)
        self.refunded_amount = money(self.refunded_amount)

    @property
    def balance(self) -> Decimal:
        return money(self.held_amount - self.applied_amount - self.refunded_amount)
