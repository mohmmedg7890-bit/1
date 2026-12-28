"""Accrual & deferral schedules (straight-line with remainder in last period)."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import ZERO, money


def straight_line_schedule(total, periods: int, start_label: str = "") -> list[dict]:
    amount = money(total)
    if periods < 1:
        raise ValueError("periods must be >= 1")
    base = money(amount / periods)
    schedule = []
    accumulated = ZERO
    for i in range(1, periods + 1):
        if i == periods:
            portion = money(amount - accumulated)
        else:
            portion = base
        accumulated = money(accumulated + portion)
        schedule.append({"period_index": i, "label": start_label, "amount": portion,
                         "cumulative": accumulated})
    return schedule


def monthly_accrual(total, months: int) -> list[Decimal]:
    return [s["amount"] for s in straight_line_schedule(total, months)]
