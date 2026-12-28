"""Indicative valuation helpers — NOT certified appraisals.

Every output carries its assumptions and a disclaimer; a licensed
valuer must opine for official purposes."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import money


def income_approach(noi, cap_rate_pct: Decimal) -> dict:
    cap = Decimal(str(cap_rate_pct))
    if cap <= 0:
        raise ValueError("cap rate must be positive")
    value = money(money(noi) / (cap / Decimal("100")))
    return {"indicative_value": value, "noi": money(noi), "cap_rate_pct": str(cap),
            "method": "income_capitalization",
            "disclaimer": "Indicative only — not a certified valuation. Assumptions must be documented and reviewed by a licensed valuer."}


def cost_approach(replacement_cost_new, accumulated_depreciation) -> dict:
    value = money(money(replacement_cost_new) - money(accumulated_depreciation))
    return {"indicative_value": value, "method": "depreciated_replacement_cost",
            "disclaimer": "Indicative only — not a certified valuation."}
