"""People records."""
from __future__ import annotations
from dataclasses import dataclass, field
from decimal import Decimal

from ..core.ids import new_id
from ..core.money import ZERO, money


@dataclass
class Employee:
    name: str
    tenant_id: str = ""
    department: str = ""
    basic_salary: Decimal = ZERO
    allowances: Decimal = ZERO
    id: str = field(default_factory=lambda: new_id("emp"))

    def __post_init__(self):
        self.basic_salary = money(self.basic_salary)
        self.allowances = money(self.allowances)


@dataclass
class LeaveBalance:
    employee_id: str
    entitled_days: Decimal = Decimal("0")
    taken_days: Decimal = Decimal("0")

    def __post_init__(self):
        self.entitled_days = Decimal(str(self.entitled_days))
        self.taken_days = Decimal(str(self.taken_days))

    @property
    def remaining(self) -> Decimal:
        return self.entitled_days - self.taken_days
