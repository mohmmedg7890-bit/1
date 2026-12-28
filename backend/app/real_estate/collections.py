"""Collections: arrears aging and payment application."""
from __future__ import annotations
from datetime import date
from decimal import Decimal

from ..accounting.receivables import aging as _aging
from ..core.money import money


def arrears(charges: list, as_of) -> dict:
    rows = [{"id": c.id, "amount": c.amount, "paid_amount": c.paid_amount,
             "due_date": c.due_date, "lease_id": c.lease_id,
             "status": "paid" if c.open_amount <= 0 else "open"} for c in charges or []]
    result = _aging(rows, as_of)
    result["buckets"] = {k: str(v) for k, v in result["buckets"].items()}
    result["total_open"] = str(result["total_open"])
    return result


def apply_payment(charges_sorted: list, amount) -> dict:
    """Apply oldest-due first. Input charges are RentCharge objects; the
    paid_amount is mutated only up to each charge's open amount."""
    remaining = money(amount)
    applied = []
    for charge in sorted(charges_sorted or [], key=lambda c: c.due_date):
        if remaining <= 0:
            break
        take = min(remaining, charge.open_amount)
        if take > 0:
            charge.paid_amount = money(charge.paid_amount + take)
            applied.append({"charge_id": charge.id, "amount": take})
            remaining = money(remaining - take)
    return {"applied": applied, "unapplied": remaining}
