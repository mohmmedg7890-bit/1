"""Variance analysis: budget vs actual with materiality flags."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import money


def variance(budget, actual, materiality_pct: Decimal = Decimal("10")) -> dict:
    budget = money(budget)
    actual = money(actual)
    diff = money(actual - budget)
    pct = round(float(diff / budget * 100), 2) if budget else None
    return {"budget": budget, "actual": actual, "variance": diff,
            "variance_pct": pct,
            "material": (pct is not None and abs(Decimal(str(pct))) >= Decimal(str(materiality_pct))),
            "direction": "unfavourable_over_spend" if diff > 0 else ("favourable" if diff < 0 else "none")}
