"""Reporting-status tracking per submitted invoice."""
from __future__ import annotations
from dataclasses import dataclass, field

from ...core.ids import new_id


@dataclass
class SubmissionRecord:
    tenant_id: str
    invoice_ref: str
    mode: str            # clearance|reporting
    zatca_uuid: str = ""
    status: str = "submitted"   # submitted|warning|error
    response_ref: str = ""
    id: str = field(default_factory=lambda: new_id("zatca_sub"))


class SubmissionArchive:
    def __init__(self):
        self.records: dict[tuple[str, str], SubmissionRecord] = {}

    def record(self, submission: SubmissionRecord) -> SubmissionRecord:
        self.records[(submission.tenant_id, submission.id)] = submission
        return submission

    def for_invoice(self, tenant_id: str, invoice_ref: str) -> list[SubmissionRecord]:
        return [r for r in self.records.values()
                if r.tenant_id == str(tenant_id) and r.invoice_ref == str(invoice_ref)]
