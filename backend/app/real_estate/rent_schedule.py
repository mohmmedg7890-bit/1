"""Rent schedules with annual escalation (exact Decimal arithmetic)."""
from __future__ import annotations
import calendar
from datetime import date
from decimal import Decimal

from ..core.money import money
from .models import RentCharge


def _add_months(first: date, months: int) -> date:
    total = (first.year * 12 + (first.month - 1)) + months
    y, m = divmod(total, 12)
    return date(y, m + 1, 1)


def generate_schedule(lease, up_to_months: int | None = None) -> list[RentCharge]:
    charges = []
    month_index = 0
    current = date(lease.start_date.year, lease.start_date.month, 1)
    while True:
        year_offset = month_index // 12
        factor = (Decimal("1") + lease.annual_escalation_pct / Decimal("100")) ** year_offset
        amount = money(lease.monthly_rent * factor)
        due = date(current.year, current.month,
                   min(lease.start_date.day, calendar.monthrange(current.year, current.month)[1]))
        if due > lease.end_date:
            break
        if up_to_months is not None and month_index >= up_to_months:
            break
        charges.append(RentCharge(lease_id=lease.id, tenant_id=lease.tenant_id,
                                  due_date=due, amount=amount, kind="rent"))
        month_index += 1
        current = _add_months(current, 1)
        if month_index > 600:  # safety
            break
    return charges
