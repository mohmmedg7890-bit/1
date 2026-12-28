"""Deadline calendar: licence renewals + monthly reporting dues."""
from __future__ import annotations
import calendar
from datetime import date, timedelta


def _month_end(year: int, month: int) -> date:
    return date(year, month, calendar.monthrange(year, month)[1])


def deadlines(facilities_licences: list[dict], year: int) -> list[dict]:
    out = []
    for item in facilities_licences or []:
        expiry = item.get("expiry_date")
        if isinstance(expiry, str):
            expiry = date.fromisoformat(expiry)
        if expiry:
            out.append({"kind": "licence_renewal", "facility_id": item.get("facility_id"),
                        "due_date": str(expiry), "days_before": 90})
    for month in range(1, 13):
        due = _month_end(year, month) + timedelta(days=15)
        out.append({"kind": "monthly_report", "month": f"{year}-{month:02d}",
                    "due_date": str(due)})
    return sorted(out, key=lambda x: x["due_date"])
