"""Fixed assets: straight-line depreciation and disposal result."""
from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal

from ..core.money import ZERO, money


@dataclass
class FixedAsset:
    name: str
    cost: Decimal
    residual_value: Decimal = ZERO
    useful_life_months: int = 60

    def __post_init__(self):
        self.cost = money(self.cost)
        self.residual_value = money(self.residual_value)
        if self.useful_life_months < 1:
            raise ValueError("useful_life_months must be >= 1")
        if self.residual_value > self.cost:
            raise ValueError("residual value cannot exceed cost")

    @property
    def depreciable(self) -> Decimal:
        return money(self.cost - self.residual_value)

    def monthly_depreciation(self) -> Decimal:
        return money(self.depreciable / self.useful_life_months)

    def accumulated(self, months_in_service: int) -> Decimal:
        months = max(0, min(months_in_service, self.useful_life_months))
        return money(self.monthly_depreciation() * months)

    def book_value(self, months_in_service: int) -> Decimal:
        return money(self.cost - self.accumulated(months_in_service))

    def disposal_result(self, months_in_service: int, proceeds) -> Decimal:
        """Positive = gain, negative = loss (informational; posting is explicit)."""
        return money(money(proceeds) - self.book_value(months_in_service))
