"""Tourism monitoring: reported figures vs internal records."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import ZERO, money


def compare_reported(records: list, reported: dict) -> dict:
    internal = money(sum((r.accommodation_revenue for r in records or []), ZERO))
    external = money((reported or {}).get("accommodation_revenue", 0))
    return {"internal_accommodation_revenue": internal, "reported_accommodation_revenue": external,
            "difference": money(internal - external), "matched": internal == external}
