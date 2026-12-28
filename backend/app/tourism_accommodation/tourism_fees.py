"""Tourism fee calculation — only under an approved, in-force rule."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import money


def calculate_fee(category: str, registry, as_of, *, unit_nights: int = 0,
                  accommodation_revenue=0) -> dict:
    rule = registry.active_rule(category, as_of)  # raises NeedsVerification if none
    if rule.basis == "per_night_unit":
        fee = money(Decimal(str(rule.params.get("per_night_unit", 0))) * Decimal(unit_nights))
    elif rule.basis == "pct_accommodation_revenue":
        fee = money(money(accommodation_revenue) * Decimal(str(rule.params.get("pct", 0))) / Decimal("100"))
    elif rule.basis == "flat_monthly":
        fee = money(rule.params.get("amount", 0))
    else:
        from ..core.errors import NeedsVerificationError
        raise NeedsVerificationError(f"Unsupported fee basis in rule: {rule.basis}")
    return {"fee": fee, "basis": rule.basis, "category": category,
            "rule_id": rule.id, "source_ref": rule.source_ref}
