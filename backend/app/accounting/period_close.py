"""Period close / controlled reopen (maker-checker on reopen)."""
from __future__ import annotations

from ..core.errors import InvalidTransitionError, PermissionDeniedError
from .models import AccountingPeriod


def close_period(period: AccountingPeriod, trial_balanced: bool, draft_count: int, actor: str) -> AccountingPeriod:
    if period.status == "closed":
        return period
    if period.status not in ("open", "reopened"):
        raise InvalidTransitionError(f"Cannot close period in status {period.status}")
    if not trial_balanced:
        raise InvalidTransitionError("Trial balance is not balanced; close blocked")
    if draft_count:
        raise InvalidTransitionError(f"{draft_count} draft entr(ies) remain; close blocked")
    period.status = "closed"
    period.closed_by = actor
    return period


def reopen_period(period: AccountingPeriod, actor: str, reason: str, closed_by: str = "") -> AccountingPeriod:
    if period.status != "closed":
        raise InvalidTransitionError("Only a closed period can be reopened")
    if not (reason or "").strip():
        raise InvalidTransitionError("Reopen requires a documented reason")
    if closed_by and str(actor) == str(closed_by):
        raise PermissionDeniedError("The closer cannot reopen their own period (maker-checker)",
                                    "لا يجوز لمن أغلق الفترة إعادة فتحها")
    period.status = "reopened"
    period.reopen_reason = reason
    return period
