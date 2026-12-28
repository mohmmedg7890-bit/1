"""Real-estate transaction tax (RETT) preparation — approved-rule rates only."""
from __future__ import annotations
from decimal import Decimal

from ..core.errors import NeedsVerificationError
from ..core.money import money


def calculate_rett(consideration, registry, as_of) -> dict:
    rule = registry.active_rule("rett_rate", as_of)
    rate = Decimal(str(rule.params.get("rate", "0")))
    tax = money(money(consideration) * rate)
    return {"consideration": money(consideration), "rate": str(rate), "rett": tax,
            "rule_version": rule.version, "source_ref": rule.source_ref,
            "note": "Preparation only; exemptions/valuation bases need the approved rule text."}
