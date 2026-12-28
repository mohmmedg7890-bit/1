"""Feasibility verdict from computed returns + stated assumptions."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import money
from .returns import irr, npv, payback


def assess(initial, cashflows: list, discount_rate_pct: Decimal) -> dict:
    value_npv = npv(discount_rate_pct, cashflows, initial)
    value_irr = irr(cashflows, initial)
    simple_pb = payback(cashflows, initial)
    discounted_pb = payback(cashflows, initial, discount_rate_pct)
    return {"initial_investment": money(initial), "npv": value_npv,
            "irr_pct": value_irr, "payback_years": simple_pb,
            "discounted_payback_years": discounted_pb,
            "npv_positive": value_npv > 0,
            "assumptions": {"discount_rate_pct": str(discount_rate_pct),
                            "cashflows": [str(money(c)) for c in cashflows or []]},
            "note": "Screening result only; risks and non-financial factors need documented review."}
