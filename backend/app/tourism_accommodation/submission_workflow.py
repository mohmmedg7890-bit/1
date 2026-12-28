"""Tourism submission workflow: conditional on a verified official channel
and an external receipt (capability registry in integrations/government)."""
from __future__ import annotations

from ..core.errors import NeedsVerificationError, ValidationAppError
from ..core.state_machine import StateMachine

_MACHINE = StateMachine({
    "prepared": {"approved"},
    "approved": {"submitted"},
    "submitted": {"receipt_verified"},
    "receipt_verified": set(),
}, initial="prepared")


def mark_submitted(state: dict, capability_verified: bool, receipt_ref: str = "") -> dict:
    if not capability_verified:
        raise NeedsVerificationError(
            "No verified official submission channel for this report",
            "لا قناة تقديم رسمية موثقة لهذا التقرير — يحتاج تحققاً")
    if not str(receipt_ref or "").strip():
        raise ValidationAppError("Submission requires the official receipt reference")
    _MACHINE.move(state, "submitted", field="status")
    state["receipt_ref"] = receipt_ref
    return state
