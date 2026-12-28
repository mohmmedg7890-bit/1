"""Leave balances: accrual projects forward; requests cannot overdraw."""
from __future__ import annotations
from decimal import Decimal

from ..core.errors import ValidationAppError
from .models import LeaveBalance


def accrue(balance: LeaveBalance, months_elapsed: int, annual_entitlement: Decimal) -> LeaveBalance:
    balance.entitled_days = Decimal(str(annual_entitlement)) * Decimal(months_elapsed) / Decimal("12")
    return balance


def request(balance: LeaveBalance, days) -> LeaveBalance:
    days = Decimal(str(days))
    if days <= 0:
        raise ValidationAppError("Leave days must be positive")
    if days > balance.remaining:
        raise ValidationAppError(f"Requested {days} days exceeds remaining {balance.remaining}")
    balance.taken_days = balance.taken_days + days
    return balance
