"""Submission workflow: prepared -> approved -> manually filed ->
receipt-verified. Local status can never claim \u00abfiled\u00bb without an
external receipt (module: integrations.zatca.submission_receipt)."""
from __future__ import annotations

from ..core.errors import InvalidTransitionError, ValidationAppError
from ..core.state_machine import StateMachine

_MACHINE = StateMachine({
    "prepared": {"approved", "draft"},
    "draft": {"prepared"},
    "approved": {"submitted_manual"},
    "submitted_manual": {"receipt_verified"},
    "receipt_verified": set(),
}, initial="prepared")


def transition(version, target: str, *, filing_reference: str = "", receipt=None) -> object:
    if target == "submitted_manual" and not str(filing_reference or "").strip():
        raise ValidationAppError("Manual filing requires the portal filing reference",
                                 "التقديم اليدوي يتطلب مرجع تقديم البوابة")
    if target == "receipt_verified":
        if receipt is None:
            raise ValidationAppError("Receipt verification requires an external receipt record",
                                     "التحقق من الاستلام يتطلب إثباتاً خارجياً")
        version.filing_reference = filing_reference or version.filing_reference
        version.receipt_reference = getattr(receipt, "external_ref", "") or str(receipt)
    _MACHINE.move(version, target)
    return version
