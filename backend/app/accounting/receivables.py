"""Receivables aging (ذمم العملاء وأعمار الديون)."""
from __future__ import annotations
from datetime import date
from decimal import Decimal

from ..core.money import ZERO, money


def aging(invoices: list[dict], as_of: date) -> dict:
    """Bucket open receivables by days past due. Inputs are plain dicts with
    amount/due_date/paid_amount|status so it composes with billing & ERP."""
    buckets = {"current": ZERO, "1_30": ZERO, "31_60": ZERO, "61_90": ZERO, "over_90": ZERO}
    total = ZERO
    open_items = []
    for inv in invoices or []:
        amount = money(inv.get("amount", 0)) - money(inv.get("paid_amount", 0))
        if amount <= 0 or inv.get("status") in ("paid", "void", "cancelled"):
            continue
        total = money(total + amount)
        due = inv.get("due_date")
        if isinstance(due, str):
            due = date.fromisoformat(due)
        days = (as_of - due).days if due else 0
        if days <= 0:
            key = "current"
        elif days <= 30:
            key = "1_30"
        elif days <= 60:
            key = "31_60"
        elif days <= 90:
            key = "61_90"
        else:
            key = "over_90"
        buckets[key] = money(buckets[key] + amount)
        open_items.append({**inv, "open_amount": str(amount), "days_past_due": max(0, days)})
    return {"as_of": as_of.isoformat(), "total_open": total, "buckets": buckets,
            "open_items": sorted(open_items, key=lambda x: -x["days_past_due"])}
