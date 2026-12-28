"""Tax calendar: periods and filing/payment due dates.

Due-date convention here (last day of the month following period end) is
the general Saudi VAT pattern — always verify against the taxpayer's
category in the portal before relying on a specific date."""
from __future__ import annotations
import calendar
from dataclasses import dataclass
from datetime import date, timedelta


@dataclass
class CalendarEntry:
    period_start: date
    period_end: date
    filing_due_date: date
    payment_due_date: date
    frequency: str


def _add_month(first_of_month: date, months: int) -> date:
    total = (first_of_month.year * 12 + (first_of_month.month - 1)) + months
    year, month = divmod(total, 12)
    return date(year, month + 1, 1)


def _month_end(year: int, month: int) -> date:
    return date(year, month, calendar.monthrange(year, month)[1])


def generate_calendar(year: int, frequency: str = "monthly") -> list[CalendarEntry]:
    if frequency not in ("monthly", "quarterly"):
        raise ValueError("frequency must be monthly or quarterly")
    step = 1 if frequency == "monthly" else 3
    entries = []
    month = 1
    while month <= 12:
        start = date(year, month, 1)
        end_month = month + step - 1
        end = _month_end(year, end_month)
        # Due date: last day of the month FOLLOWING the period end.
        due = _add_month(date(end.year, end.month, 1), 2) - timedelta(days=1)
        entries.append(CalendarEntry(start, end, due, due, frequency))
        month += step
    return entries


def period_containing(day: date, frequency: str = "monthly") -> CalendarEntry:
    for entry in generate_calendar(day.year, frequency):
        if entry.period_start <= day <= entry.period_end:
            return entry
    raise ValueError(f"No period contains {day}")
