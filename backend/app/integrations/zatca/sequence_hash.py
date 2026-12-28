"""Invoice sequence + previous-invoice hash chaining (Phase 2 integrity).

PIH = Base64(SHA-256(previous invoice XML)). The first invoice uses the
zero-hash defined by the implementation guide."""
from __future__ import annotations
import base64
import hashlib
from dataclasses import dataclass, field

from ...core.ids import new_id

ZERO_HASH_B64 = base64.b64encode(bytes(32)).decode("ascii")


def invoice_hash(xml_bytes: bytes) -> str:
    return base64.b64encode(hashlib.sha256(xml_bytes).digest()).decode("ascii")


@dataclass
class ChainState:
    tenant_id: str
    last_sequence: int = 0
    previous_hash: str = ZERO_HASH_B64
    id: str = field(default_factory=lambda: new_id("chain"))


class InvoiceChain:
    def __init__(self):
        self.states: dict[str, ChainState] = {}

    def get(self, tenant_id: str) -> ChainState:
        key = str(tenant_id)
        if key not in self.states:
            self.states[key] = ChainState(tenant_id=key)
        return self.states[key]

    def next(self, tenant_id: str, xml_bytes: bytes) -> dict:
        """Assign (ICV, PIH) for this invoice and advance the chain."""
        state = self.get(tenant_id)
        icv = state.last_sequence + 1
        pih = state.previous_hash
        state.last_sequence = icv
        state.previous_hash = invoice_hash(xml_bytes)
        return {"invoice_counter_value": icv, "previous_invoice_hash": pih,
                "invoice_hash": state.previous_hash}
