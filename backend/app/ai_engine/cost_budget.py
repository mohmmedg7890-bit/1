"""Model-consumption budget per tenant/task (cost guardrail)."""
from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal

from ..core.errors import AppError
from ..core.money import money


class BudgetExceededError(AppError):
    code = "budget_exceeded"; status = 429


@dataclass
class CostBudget:
    limit: Decimal
    spent: Decimal = Decimal("0.00")
    currency: str = "SAR"

    def __post_init__(self):
        self.limit = money(self.limit)
        self.spent = money(self.spent)

    @property
    def remaining(self) -> Decimal:
        return money(self.limit - self.spent)

    def can_spend(self, amount) -> bool:
        return money(amount) <= self.remaining

    def record(self, amount) -> Decimal:
        cost = money(amount)
        if cost > self.remaining:
            raise BudgetExceededError(
                f"Cost budget exceeded: need {cost}, remaining {self.remaining}",
                "تجاوزت التكلفة الميزانية المحددة")
        self.spent = money(self.spent + cost)
        return self.spent
