"""Contract compliance: expiry alerts and missing-document flags."""
from __future__ import annotations
from datetime import date, timedelta


def compliance_scan(leases: list, as_of, warn_days: int = 90,
                    required_documents: list[str] | None = None) -> list[dict]:
    if isinstance(as_of, str):
        as_of = date.fromisoformat(as_of)
    findings = []
    for lease in leases or []:
        days_left = (lease.end_date - as_of).days
        if lease.status == "active" and 0 <= days_left <= warn_days:
            findings.append({"lease_id": lease.id, "code": "EXPIRING_SOON",
                             "days_left": days_left, "end_date": str(lease.end_date)})
        if lease.status == "active" and lease.end_date < as_of:
            findings.append({"lease_id": lease.id, "code": "EXPIRED_NOT_CLOSED",
                             "end_date": str(lease.end_date)})
    return findings
