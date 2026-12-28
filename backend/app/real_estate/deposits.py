"""Security deposits: held -> applied/refunded, never negative."""
from __future__ import annotations
from decimal import Decimal

from ..core.errors import ValidationAppError
from ..core.money import money
from .models import Deposit


def apply_deductions(deposit: Deposit, amount, reason: str = "") -> Deposit:
    amount = money(amount)
    if amount > deposit.balance:
        raise ValidationAppError(
            f"Deduction {amount} exceeds deposit balance {deposit.balance}",
            "الخصم يتجاوز رصيد التأمين")
    deposit.applied_amount = money(deposit.applied_amount + amount)
    _ = reason
    return deposit


def refund(deposit: Deposit, amount=None) -> Deposit:
    amount = deposit.balance if amount is None else money(amount)
    if amount > deposit.balance:
        raise ValidationAppError("Refund exceeds deposit balance")
    deposit.refunded_amount = money(deposit.refunded_amount + amount)
    return deposit
