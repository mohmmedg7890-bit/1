"""Close/nightly jobs (declared handlers; wired to Celery tasks in celery_app).

These functions are importable and unit-testable without a broker."""
from __future__ import annotations


def night_audit_all(tenants: list[dict]) -> list[dict]:
    """tenants would carry per-tenant hotel service handles in production;
    here we return the per-tenant plan that the worker executes."""
    return [{"tenant_id": t.get("tenant_id"), "action": "run_night_audit",
             "business_date": t.get("business_date")} for t in tenants or []]


def tax_deadline_scan(returns: list[dict], as_of) -> list[dict]:
    findings = []
    for item in returns or []:
        due = item.get("due_date")
        if due and str(as_of) >= str(due) and item.get("status") not in ("filed", "paid"):
            findings.append({"return_id": item.get("id"), "code": "OVERDUE_UNFILED",
                             "due_date": str(due)})
    return findings


def retention_sweep(documents: list, as_of) -> list[dict]:
    from ..documents.retention import disposition
    return [{"document_id": d.id, "disposition": disposition(d, as_of)}
            for d in documents or [] if disposition(d, as_of) == "eligible_for_deletion_review"]


def backup_check(last_backup_at=None, as_of=None) -> dict:
    if last_backup_at is None:
        return {"ok": False, "reason": "no backup recorded"}
    age_days = None
    try:
        from datetime import datetime, date
        convert = lambda v: v if isinstance(v, (date, datetime)) else date.fromisoformat(str(v)[:10])
        age_days = (convert(as_of) - convert(last_backup_at)).days if as_of else None
    except Exception:
        age_days = None
    return {"ok": age_days is not None and age_days <= 2,
            "age_days": age_days, "threshold_days": 2}
