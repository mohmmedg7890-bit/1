"""Archive of ZATCA responses (evidence for audit)."""
from __future__ import annotations
from dataclasses import dataclass, field
import hashlib
import json

from ...core.ids import new_id
from ...core.time import now_utc


@dataclass
class ZatcaResponse:
    tenant_id: str
    invoice_ref: str
    status_code: int
    payload: dict = field(default_factory=dict)
    fingerprint: str = ""
    id: str = field(default_factory=lambda: new_id("zatca_resp"))
    received_at: object = field(default_factory=now_utc)

    def __post_init__(self):
        canonical = json.dumps(self.payload, sort_keys=True, ensure_ascii=False, default=str)
        self.fingerprint = hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class ResponseArchive:
    def __init__(self):
        self.responses: dict[tuple[str, str], ZatcaResponse] = {}

    def store(self, response: ZatcaResponse) -> ZatcaResponse:
        self.responses[(response.tenant_id, response.id)] = response
        return response

    def for_invoice(self, tenant_id: str, invoice_ref: str) -> list[ZatcaResponse]:
        return [r for r in self.responses.values()
                if r.tenant_id == str(tenant_id) and r.invoice_ref == str(invoice_ref)]
