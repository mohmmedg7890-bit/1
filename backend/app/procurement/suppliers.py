"""Supplier scoring from recorded performance (delivery/quality/price)."""
from __future__ import annotations
from decimal import Decimal


def score_supplier(metrics: dict) -> dict:
    """metrics: on_time_rate (0..1), defect_rate (0..1), price_index (<=1 best is low)."""
    on_time = Decimal(str(metrics.get("on_time_rate", 0)))
    defects = Decimal(str(metrics.get("defect_rate", 0)))
    if not (Decimal("0") <= on_time <= Decimal("1")):
        raise ValueError("on_time_rate must be within 0..1")
    if not (Decimal("0") <= defects <= Decimal("1")):
        raise ValueError("defect_rate must be within 0..1")
    score = (on_time * Decimal("100")) - (defects * Decimal("100"))
    return {"score": round(float(score), 2),
            "band": "preferred" if score >= 85 else ("acceptable" if score >= 60 else "review")}
