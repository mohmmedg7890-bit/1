"""Investment study inputs."""
from __future__ import annotations
from dataclasses import dataclass, field
from decimal import Decimal

from ..core.ids import new_id
from ..core.money import ZERO, money


@dataclass
class CashflowSeries:
    initial_investment: Decimal
    annual_net_cashflows: list = field(default_factory=list)
    currency: str = "SAR"

    def __post_init__(self):
        self.initial_investment = money(self.initial_investment)
        self.annual_net_cashflows = [money(c) for c in self.annual_net_cashflows]
