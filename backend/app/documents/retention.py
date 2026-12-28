"""Retention policy evaluation (periods are configurable, sourced)."""
from __future__ import annotations
from datetime import date, timedelta


def retention_until(uploaded, years: int) -> date:
    if isinstance(uploaded, str):
        uploaded = date.fromisoformat(uploaded[:10])
    try:
        return uploaded.replace(year=uploaded.year + int(years))
    except ValueError:  # Feb 29
        return uploaded.replace(year=uploaded.year + int(years), day=28)


def disposition(record, as_of) -> str:
    if record.retention_until is None:
        return "keep_undefined"
    if isinstance(as_of, str):
        as_of = date.fromisoformat(as_of)
    until = record.retention_until
    if isinstance(until, str):
        until = date.fromisoformat(until[:10])
    return "eligible_for_deletion_review" if as_of > until else "retain"
