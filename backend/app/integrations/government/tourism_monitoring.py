"""tourism monitoring adapter — manual handoff by default (capability registry governs).

Prepares a submission packet; a human submits via the official portal and
records the receipt. Machine submission is refused unless the capability
registry marks the channel verified."""
from __future__ import annotations
from dataclasses import dataclass, field

from ...core.errors import CapabilityNotVerifiedError
from ...core.ids import new_id
from .capability_registry import CapabilityRegistry


@dataclass
class SubmissionPacket:
    tenant_id: str
    domain: str = "tourism_monitoring"
    payload: dict = field(default_factory=dict)
    status: str = "prepared"     # prepared|submitted_manually
    receipt_ref: str = ""
    id: str = field(default_factory=lambda: new_id("packet"))


class TourismMonitoringAdapter:
    domain = "tourism_monitoring"

    def __init__(self, registry: CapabilityRegistry | None = None):
        self.registry = registry or CapabilityRegistry()

    def prepare(self, tenant_id: str, payload: dict) -> SubmissionPacket:
        return SubmissionPacket(tenant_id=str(tenant_id), payload=dict(payload))

    def submit_machine(self, packet: SubmissionPacket) -> dict:
        self.registry.require_machine_channel(self.domain)
        raise CapabilityNotVerifiedError(
            "Machine channel verified in registry but no transport is configured in this build",
            "القناة موثقة لكن لا يوجد ناقل مهيأ في هذه النسخة")

    def record_receipt(self, packet: SubmissionPacket, receipt_ref: str) -> SubmissionPacket:
        from ...core.errors import ValidationAppError
        if not str(receipt_ref or "").strip():
            raise ValidationAppError("Recording a submission requires the official receipt reference")
        packet.receipt_ref = receipt_ref
        packet.status = "submitted_manually"
        return packet
