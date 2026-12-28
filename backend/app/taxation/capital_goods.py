"""Capital-goods scheme adjustments (change-of-use over the adjustment period)."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import ZERO, money


def adjustment_years(asset_kind: str) -> int:
    """Common scheme horizons; confirm against the approved rule for the taxpayer."""
    return 10 if str(asset_kind).lower() in ("real_estate", "building") else 5


def annual_adjustment(input_vat_claimed, initial_taxable_use_pct: int,
                      current_taxable_use_pct: int, asset_kind: str = "goods") -> dict:
    years = adjustment_years(asset_kind)
    total_input = money(input_vat_claimed)
    change = Decimal(current_taxable_use_pct - initial_taxable_use_pct) / Decimal("100")
    per_year = money(total_input * change / Decimal(years))
    return {"adjustment_years": years, "annual_adjustment": per_year,
            "direction": "repay" if per_year < 0 else ("claim_more" if per_year > 0 else "none"),
            "total_if_unchanged": money(per_year * years)}
