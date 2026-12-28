"""Input-VAT eligibility incl. partial-exemption pro-rata."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import ZERO, money


def taxable_ratio(taxable_supplies, exempt_supplies) -> Decimal:
    """Pro-rata recovery ratio (commonly applied annually). Values are
    net supplies in the same period; out-of-scope supplies are excluded
    by the caller per the approved method."""
    taxable = money(taxable_supplies)
    exempt = money(exempt_supplies)
    total = money(taxable + exempt)
    if total == 0:
        return Decimal("1.0000") if taxable else Decimal("0.0000")
    return (taxable / total).quantize(Decimal("0.0001"))


def deductible_input(input_vat, taxable_supplies, exempt_supplies, method: str = "pro_rata") -> dict:
    amount = money(input_vat)
    if method == "full":
        return {"deductible": amount, "ratio": Decimal("1"), "method": method}
    if method == "none":
        return {"deductible": ZERO, "ratio": Decimal("0"), "method": method}
    if method != "pro_rata":
        raise ValueError(f"Unknown deduction method {method!r}")
    ratio = taxable_ratio(taxable_supplies, exempt_supplies)
    return {"deductible": money(amount * ratio), "ratio": ratio, "method": method}
