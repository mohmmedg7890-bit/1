"""Intercompany balances: mirror entries must agree across entities."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import money


def check_mirror(entries_a: list, entries_b: list) -> dict:
    """Compare amounts booked as receivable/payable between two related
    entities; any difference is a finding, never silently netted."""
    def total(entries):
        return money(sum((money(e.get("amount", 0)) for e in entries or []), Decimal("0.00")))
    a, b = total(entries_a), total(entries_b)
    return {"entity_a_total": a, "entity_b_total": b, "difference": money(a - b),
            "matched": a == b}
