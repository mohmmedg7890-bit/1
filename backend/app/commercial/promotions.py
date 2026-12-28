"""Promotions analysis with discount-cap guardrails."""
from __future__ import annotations
from decimal import Decimal

from ..core.errors import ValidationAppError
from ..core.money import money


def evaluate_promotion(list_price, discount_pct: Decimal, max_discount_pct: Decimal,
                       cost: Decimal = Decimal("0")) -> dict:
    discount = Decimal(str(discount_pct))
    if discount > Decimal(str(max_discount_pct)):
        raise ValidationAppError(
            f"Discount {discount}% exceeds the configured cap {max_discount_pct}%",
            "نسبة الخصم تتجاوز الحد الأقصى المسموح")
    final = money(money(list_price) * (Decimal("1") - discount / Decimal("100")))
    margin = money(final - money(cost)) if cost else None
    return {"final_price": final, "discount_pct": str(discount),
            "margin_after_cost": margin,
            "margin_positive": (margin is None or margin >= 0)}
