"""Channel manager: push rates/availability to channels (approval-gated)."""
from __future__ import annotations
from decimal import Decimal

from ..core.errors import PermissionDeniedError
from ..core.money import money


def build_push(unit_id: str, dates_rates: dict, approved_by: str = "") -> dict:
    """Rate pushes require an approver (commercial guardrails)."""
    if not approved_by:
        raise PermissionDeniedError("Channel rate pushes require an approver",
                                    "دفع الأسعار للقنوات يتطلب معتمِداً")
    return {"unit_id": str(unit_id), "approved_by": approved_by,
            "entries": [{"date": str(d), "rate": str(money(r))} for d, r in sorted(dates_rates.items())]}


def parity_check(pushed: dict[str, Decimal], direct_rate) -> dict:
    """Flag channels pushing below the direct rate by more than 0 (parity policy input)."""
    direct = money(direct_rate)
    findings = [{"channel": c, "rate": str(money(r)), "direct": str(direct)}
                for c, r in (pushed or {}).items() if money(r) < direct]
    return {"parity_ok": not findings, "findings": findings}
