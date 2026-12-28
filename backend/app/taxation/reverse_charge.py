"""Reverse-charge self-assessment where the approved rule applies.

Conditions (non-resident supplier etc.) must be established by the
caller against an approved rule — this helper only does the arithmetic
and refuses to guess applicability."""
from __future__ import annotations
from decimal import Decimal

from ..core.errors import NeedsVerificationError
from ..core.money import money


def reverse_charge(net_amount, rate, conditions_met: bool, rule_ref: str = "") -> dict:
    if not conditions_met:
        raise NeedsVerificationError(
            "Reverse-charge conditions are not established for this supply",
            "شروط الاحتساب العكسي غير مثبتة لهذه التوريدة — يحتاج تحققاً")
    if not rule_ref:
        raise NeedsVerificationError("Reverse charge requires an approved rule reference",
                                     "الاحتساب العكسي يتطلب مرجع قاعدة معتمدة")
    vat = money(money(net_amount) * Decimal(str(rate)))
    return {"net": money(net_amount), "vat_self_assessed": vat,
            "output_vat": vat, "input_vat_deductible_candidate": vat,
            "net_effect_if_fully_deductible": money(vat - vat), "rule_ref": rule_ref}
