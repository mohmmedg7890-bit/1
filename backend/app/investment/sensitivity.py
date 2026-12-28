"""Sensitivity tables: shock cashflows and recompute NPV."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import money
from .returns import npv


def sensitivity(initial, cashflows: list, discount_rate_pct, revenue_shocks_pct: dict | None = None) -> dict:
    shocks = revenue_shocks_pct or {"-20%": Decimal("-20"), "-10%": Decimal("-10"),
                                    "base": Decimal("0"), "+10%": Decimal("10"), "+20%": Decimal("20")}
    out = {}
    for label, pct in shocks.items():
        factor = Decimal("1") + Decimal(str(pct)) / Decimal("100")
        shocked = [money(money(cf) * factor) for cf in cashflows or []]
        out[label] = npv(discount_rate_pct, shocked, initial)
    return {"npv_by_shock": {k: str(v) for k, v in out.items()},
            "base_npv": str(out.get("base", npv(discount_rate_pct, cashflows, initial)))}
