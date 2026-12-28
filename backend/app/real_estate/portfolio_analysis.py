"""Portfolio analytics across properties."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import ZERO, money


def analyze(properties_stats: list[dict]) -> dict:
    """Each row: {property_id, noi, gross_rent, collected, units, leased_units}"""
    noi = money(sum((money(r.get("noi", 0)) for r in properties_stats or []), ZERO))
    gross = money(sum((money(r.get("gross_rent", 0)) for r in properties_stats or []), ZERO))
    collected = money(sum((money(r.get("collected", 0)) for r in properties_stats or []), ZERO))
    units = sum(int(r.get("units", 0)) for r in properties_stats or [])
    leased = sum(int(r.get("leased_units", 0)) for r in properties_stats or [])
    return {"properties": len(properties_stats or []), "noi": noi, "gross_rent": gross,
            "collection_rate": (round(float(collected / gross), 4) if gross else None),
            "occupancy_rate": (round(leased / units, 4) if units else None)}
