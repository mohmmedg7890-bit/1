"""Official receipts: evidence that a government submission actually happened."""
from __future__ import annotations
from dataclasses import dataclass, field

from ...core.errors import ValidationAppError
from ...core.ids import new_id
from ...core.time import now_utc


@dataclass
class OfficialReceipt:
    tenant_id: str
    domain: str
    reference_no: str
    submitted_by: str = ""
    id: str = field(default_factory=lambda: new_id("receipt"))
    recorded_at: object = field(default_factory=now_utc)


class OfficialReceipts:
    def __init__(self):
        self.receipts: dict[tuple[str, str], OfficialReceipt] = {}

    def record(self, tenant_id: str, domain: str, reference_no: str,
               submitted_by: str = "") -> OfficialReceipt:
        if not str(reference_no or "").strip():
            raise ValidationAppError("Official submissions require the receipt/reference number",
                                     "التقديم الرسمي يتطلب رقم المرجع/الإيصال")
        receipt = OfficialReceipt(tenant_id=str(tenant_id), domain=str(domain),
                                  reference_no=str(reference_no), submitted_by=submitted_by)
        self.receipts[(str(tenant_id), receipt.id)] = receipt
        return receipt

    def for_domain(self, tenant_id: str, domain: str) -> list[OfficialReceipt]:
        return [r for r in self.receipts.values()
                if r.tenant_id == str(tenant_id) and r.domain == str(domain)]


def is_submitted(receipts: list) -> bool:
    return bool(receipts)
