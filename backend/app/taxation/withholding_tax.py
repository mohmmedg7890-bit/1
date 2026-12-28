"""Withholding tax preparation — rate only from an approved registry rule."""
from __future__ import annotations
from decimal import Decimal

from ..core.errors import NeedsVerificationError
from ..core.money import money


def calculate_withholding(amount, category: str, registry, as_of) -> dict:
    rule = registry.active_rule("withholding_rate", as_of)  # raises NeedsVerification if absent
    rates = rule.params.get("rates", {})
    if category not in rates:
        raise NeedsVerificationError(
            f"No approved withholding rate for category {category!r}",
            f"لا نسبة استقطاع معتمدة لفئة {category} — يحتاج تحققاً")
    rate = Decimal(str(rates[category]))
    tax = money(money(amount) * rate)
    return {"amount": money(amount), "category": category, "rate": str(rate),
            "withholding_tax": tax, "rule_version": rule.version, "source_ref": rule.source_ref}
