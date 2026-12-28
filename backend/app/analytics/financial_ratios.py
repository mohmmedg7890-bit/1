"""Financial ratios with guarded denominators (None + gap, never div-by-zero)."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import money


def _ratio(numerator, denominator):
    if denominator is None or money(denominator) == 0:
        return None
    return round(float(money(numerator) / money(denominator)), 4)


def ratios(current_assets, current_liabilities, total_liabilities, equity,
           revenue, net_income, total_assets) -> dict:
    return {
        "current_ratio": _ratio(current_assets, current_liabilities),
        "debt_to_equity": _ratio(total_liabilities, equity),
        "net_margin_pct": (round(float(money(net_income) / money(revenue) * 100), 2)
                           if revenue else None),
        "return_on_assets_pct": (round(float(money(net_income) / money(total_assets) * 100), 2)
                                 if total_assets else None),
        "note": "None means an input was missing/zero — dashboards must surface the gap.",
    }
