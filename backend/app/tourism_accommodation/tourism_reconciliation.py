"""Reconcile tourism accommodation revenue with the general ledger."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import ZERO, money
from .tourism_revenue import split_revenue


def reconcile(records: list, ledger_accommodation_revenue) -> dict:
    split = split_revenue(records)
    ledger = money(ledger_accommodation_revenue)
    diff = money(split["accommodation_revenue"] - ledger)
    return {"tourism_accommodation_revenue": split["accommodation_revenue"],
            "ledger_accommodation_revenue": ledger, "difference": diff,
            "matched": diff == 0,
            "note": "One entry, classified once — never re-entered three times (spec closing cycle)."}
