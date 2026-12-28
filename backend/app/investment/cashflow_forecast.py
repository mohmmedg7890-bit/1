"""Cash-flow forecasting from stated assumptions (growth/inflation split)."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import money


def forecast(base_revenue, growth_pct: Decimal, years: int,
             margin_pct: Decimal | None = None) -> list[Decimal]:
    """Returns net cashflows assuming margin_pct of revenue (default: all)."""
    revenue = money(base_revenue)
    growth = Decimal("1") + Decimal(str(growth_pct)) / Decimal("100")
    margin_factor = Decimal("1") if margin_pct is None else Decimal(str(margin_pct)) / Decimal("100")
    out = []
    current = revenue
    for _ in range(years):
        current = money(current * growth)
        out.append(money(current * margin_factor))
    return out
