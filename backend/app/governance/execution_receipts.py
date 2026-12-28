"""Execution receipts: proof from the external source, stored independently
of local state (no \u00absubmitted\u00bb status without one — spec rule 9)."""
from __future__ import annotations
import hashlib
import json
from dataclasses import dataclass, field

from ..core.ids import new_id
from ..core.time import now_utc


@dataclass
class ExecutionReceipt:
    tenant_id: str
    action: str
    external_ref: str
    source: str = ""            # portal|zatca|bank|booking|manual_entry
    evidence: dict = field(default_factory=dict)
    id: str = field(default_factory=lambda: new_id("receipt"))
    received_at: object = field(default_factory=now_utc)

    def fingerprint(self) -> str:
        payload = {"tenant_id": self.tenant_id, "action": self.action,
                   "external_ref": self.external_ref, "source": self.source,
                   "evidence": self.evidence}
        return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()


class ReceiptStore:
    def __init__(self):
        self.receipts: list[ExecutionReceipt] = []

    def record(self, tenant_id, action, external_ref, source="", evidence=None) -> ExecutionReceipt:
        if not str(external_ref or "").strip():
            from ..core.errors import ValidationAppError
            raise ValidationAppError("An external receipt reference is required",
                                     "مرجع الإثبات الخارجي مطلوب")
        receipt = ExecutionReceipt(tenant_id=str(tenant_id), action=action,
                                   external_ref=str(external_ref), source=source,
                                   evidence=evidence or {})
        self.receipts.append(receipt)
        return receipt

    def has_proof(self, tenant_id: str, action: str, external_ref: str = "") -> bool:
        return any(r.tenant_id == str(tenant_id) and r.action == action
                   and (not external_ref or r.external_ref == external_ref)
                   for r in self.receipts)

    def for_tenant(self, tenant_id: str) -> list[ExecutionReceipt]:
        return [r for r in self.receipts if r.tenant_id == str(tenant_id)]
