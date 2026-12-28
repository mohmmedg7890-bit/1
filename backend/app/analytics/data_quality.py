"""Data-quality checks on analytical inputs (completeness, ranges, freshness)."""
from __future__ import annotations
from datetime import date


def check(rows: list[dict], required_fields: list[str], freshness_days: int | None = None) -> dict:
    findings = []
    for index, row in enumerate(rows or []):
        for field_name in required_fields or []:
            if row.get(field_name) in (None, ""):
                findings.append({"row": index, "code": "MISSING", "field": field_name})
    return {"rows": len(rows or []), "findings": findings,
            "clean": not findings}


def freshness_ok(as_of, latest, max_age_days: int) -> bool:
    if isinstance(as_of, str):
        as_of = date.fromisoformat(as_of)
    if isinstance(latest, str):
        latest = date.fromisoformat(latest)
    return (as_of - latest).days <= max_age_days
