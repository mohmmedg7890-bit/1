"""Tourism revenue split: accommodation vs other (single entry, classified)."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import ZERO, money


def split_revenue(records: list) -> dict:
    accommodation = money(sum((r.accommodation_revenue for r in records or []), ZERO))
    other = money(sum((r.other_revenue for r in records or []), ZERO))
    return {"accommodation_revenue": accommodation, "other_revenue": other,
            "total": money(accommodation + other)}
