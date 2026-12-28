"""Phase 4 — human review & approval (المراجعة والاعتماد البشري).

This gate is intentionally non-bypassable in code, not just in process docs:

    draft ──submit──▶ pending_review ──approve──▶ approved ──mark_filed──▶ filed ──archive──▶ archived
                          │  ▲
                       reject  └── revise (back to draft)
                          ▼
                       rejected

- ``approve`` is blocked while ERROR findings exist, unless the reviewer
  supplies an explicit ``override_reason`` (recorded in the audit history).
- ``mark_filed`` records a *manual* filing on the ZATCA portal
  (``manual_portal`` / ``manual_mobile_app``, authenticated via Nafath).
  Filing the VAT *return* through an automated ZATCA API
  (``zatca_tax_return_api``) is rejected: no such public API is officially
  announced — it would require formal coordination with ZATCA. Invoice
  clearance/reporting through FATOORA Phase 2 is a different channel and
  is tracked per-invoice (``fatoora_uuid``), not here.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from decimal import Decimal

from .models import Finding, ReturnStatus, Severity

MANUAL_FILING_CHANNELS = {"manual_portal", "manual_mobile_app"}
BLOCKED_FILING_CHANNEL = "zatca_tax_return_api"


class InvalidTransitionError(ValueError):
    """Raised for illegal status transitions or blocked approvals."""


@dataclass
class ReviewAction:
    timestamp: str
    actor: str
    action: str
    comment: str = ""

    def to_dict(self) -> dict:
        return {"timestamp": self.timestamp, "actor": self.actor,
                "action": self.action, "comment": self.comment}


@dataclass
class TaxReturnWorkflow:
    period_start: date
    period_end: date
    net_vat_due: Decimal = Decimal("0.00")
    status: ReturnStatus = ReturnStatus.DRAFT
    history: list[ReviewAction] = field(default_factory=list)
    filing_reference: str | None = None   # ZATCA portal submission reference
    receipt_reference: str | None = None  # إشعار الاستلام reference

    def _log(self, actor: str, action: str, comment: str = "") -> None:
        self.history.append(ReviewAction(
            timestamp=datetime.now(timezone.utc).isoformat(),
            actor=actor, action=action, comment=comment))

    def _transition(self, allowed: set[ReturnStatus], target: ReturnStatus,
                    actor: str, action: str, comment: str = "") -> None:
        if self.status not in allowed:
            raise InvalidTransitionError(
                f"Cannot {action} from status '{self.status.value}'; "
                f"allowed from: {sorted(s.value for s in allowed)}")
        self.status = target
        self._log(actor, action, comment)

    # -- transitions --------------------------------------------------------
    def submit_for_review(self, actor: str) -> None:
        self._transition({ReturnStatus.DRAFT}, ReturnStatus.PENDING_REVIEW,
                         actor, "submit_for_review")

    def approve(self, actor: str, findings: list[Finding] | tuple = (),
                override_reason: str | None = None) -> None:
        errors = [f for f in findings if f.severity is Severity.ERROR]
        if errors and not (override_reason or "").strip():
            codes = ", ".join(sorted({f.code for f in errors}))
            raise InvalidTransitionError(
                f"Approval blocked: {len(errors)} unresolved ERROR finding(s) "
                f"[{codes}]. Resolve them or pass an explicit override_reason.")
        comment = f"override: {override_reason}" if override_reason else ""
        self._transition({ReturnStatus.PENDING_REVIEW}, ReturnStatus.APPROVED,
                         actor, "approve", comment)

    def reject(self, actor: str, reason: str) -> None:
        if not (reason or "").strip():
            raise InvalidTransitionError("Reject requires a reason (recorded in audit history).")
        self._transition({ReturnStatus.PENDING_REVIEW}, ReturnStatus.REJECTED,
                         actor, "reject", reason)

    def revise(self, actor: str) -> None:
        self._transition({ReturnStatus.REJECTED}, ReturnStatus.DRAFT, actor, "revise")

    def mark_filed(self, actor: str, filing_reference: str,
                   receipt_reference: str | None = None,
                   filing_channel: str = "manual_portal") -> None:
        if filing_channel == BLOCKED_FILING_CHANNEL:
            raise InvalidTransitionError(
                "Automated VAT-return filing via a ZATCA API is not an officially "
                "announced channel; it requires formal coordination with ZATCA. "
                "File manually via the ZATCA portal (Nafath) and record the reference.")
        if filing_channel not in MANUAL_FILING_CHANNELS:
            raise InvalidTransitionError(
                f"Unknown filing_channel '{filing_channel}'; "
                f"use one of {sorted(MANUAL_FILING_CHANNELS)}.")
        if not (filing_reference or "").strip():
            raise InvalidTransitionError("mark_filed requires the portal filing_reference.")
        self._transition({ReturnStatus.APPROVED}, ReturnStatus.FILED,
                         actor, "mark_filed",
                         f"channel={filing_channel} ref={filing_reference}")
        self.filing_reference = filing_reference
        self.receipt_reference = receipt_reference

    def archive(self, actor: str) -> None:
        self._transition({ReturnStatus.FILED}, ReturnStatus.ARCHIVED, actor, "archive")
