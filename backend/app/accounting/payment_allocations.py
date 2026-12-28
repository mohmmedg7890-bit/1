"""Allocate payments to open invoices (oldest first), never over-allocating."""
from __future__ import annotations
from decimal import Decimal

from ..core.errors import ValidationAppError
from ..core.money import ZERO, money


def allocate_oldest_first(payment_amount, open_invoices: list[dict]) -> dict:
    """open_invoices: dicts with id, amount, paid_amount, due_date.
    Returns allocations + any unapplied remainder (credit balance).
    Over-allocation beyond the payment is rejected, never guessed."""
    remaining = money(payment_amount)
    if remaining < 0:
        raise ValidationAppError("Payment amount cannot be negative")
    ordered = sorted(open_invoices or [],
                     key=lambda i: (str(i.get("due_date", "")), str(i.get("id", ""))))
    allocations = []
    for inv in ordered:
        if remaining <= 0:
            break
        open_amt = money(inv.get("amount", 0)) - money(inv.get("paid_amount", 0))
        if open_amt <= 0:
            continue
        take = min(remaining, open_amt)
        allocations.append({"invoice_id": inv.get("id"), "amount": take})
        remaining = money(remaining - take)
    return {"allocations": allocations, "unapplied": remaining}
