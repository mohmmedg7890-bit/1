"""Property reports from lease/collection inputs."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import ZERO, money
from ..real_estate.occupancy import occupancy as _occ
from ..real_estate.portfolio_analysis import analyze


def property_report(units: list, leases: list, charges: list[dict], as_of=None) -> dict:
    occ = _occ(units, leases, as_of)
    rows = [{"gross_rent": sum((money(c.get("amount", 0)) for c in charges or []), ZERO),
             "collected": sum((money(c.get("paid_amount", 0)) for c in charges or []), ZERO),
             "units": occ["total_units"], "leased_units": occ["leased_units"]}]
    summary = analyze(rows)
    return {"kind": "property", **occ, "gross_rent": str(summary["gross_rent"]),
            "collection_rate": summary["collection_rate"]}
