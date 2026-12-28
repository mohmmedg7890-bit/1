"""VAT-return portal adapter — ASSIST ONLY, never submits.

There is no officially announced API for automated VAT-return filing.
This adapter builds the filing packet and records the manually obtained
ZATCA receipt. The human files via the portal (with Nafath) and the
receipt is entered here; without it the return is never \u00abfiled\u00bb."""
from __future__ import annotations
from dataclasses import dataclass, field

from ...core.errors import ValidationAppError
from ...core.ids import new_id
from ...core.money import money
from ...core.time import now_utc


@dataclass
class FilingPacket:
    tenant_id: str
    period_label: str
    net_vat_due: object
    summary_lines: list = field(default_factory=list)
    status: str = "prepared"     # prepared|approved|filed_manually|receipt_recorded
    receipt_ref: str = ""
    id: str = field(default_factory=lambda: new_id("packet"))


class VatPortalAdapter:
    def prepare(self, tenant_id: str, period_label: str, calculation,
                evidence_refs: list | None = None) -> FilingPacket:
        lines = [f"Output VAT: {money(calculation.output_vat)}",
                 f"Deductible input VAT: {money(calculation.deductible_input_vat)}",
                 f"Net VAT due: {money(calculation.net_vat_due)}"]
        if evidence_refs:
            lines.append(f"Evidence ({len(evidence_refs)}): " + ", ".join(map(str, evidence_refs)))
        return FilingPacket(tenant_id=str(tenant_id), period_label=str(period_label),
                            net_vat_due=money(calculation.net_vat_due), summary_lines=lines)

    def record_manual_receipt(self, packet: FilingPacket, receipt_ref: str,
                              approved_by: str = "") -> FilingPacket:
        if not str(receipt_ref or "").strip():
            raise ValidationAppError("A return cannot be marked filed without the ZATCA receipt reference",
                                     "لا يمكن اعتبار الإقرار مقدّماً دون مرجع إيصال زاتكا")
        if not approved_by:
            raise ValidationAppError("Manual filing requires the approver who filed it (human approval is mandatory)")
        packet.receipt_ref = receipt_ref
        packet.status = "receipt_recorded"
        return packet
