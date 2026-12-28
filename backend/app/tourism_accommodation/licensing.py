"""Licence validity tracking."""
from __future__ import annotations
from datetime import date, timedelta


def licence_status(licence, as_of, warn_days: int = 90) -> dict:
    if licence.expiry_date is None:
        return {"status": "unknown_expiry", "days_left": None, "licence_id": licence.id}
    if isinstance(as_of, str):
        as_of = date.fromisoformat(as_of)
    days = (licence.expiry_date - as_of).days
    if days < 0:
        status = "expired"
    elif days <= warn_days:
        status = "expiring_soon"
    else:
        status = "valid"
    return {"status": status, "days_left": days, "expiry_date": str(licence.expiry_date),
            "licence_id": licence.id, "licence_type": licence.licence_type}
