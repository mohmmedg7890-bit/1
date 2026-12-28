"""Real-estate route handlers."""
from __future__ import annotations

from ..core.money import money
from .collections import arrears
from .models import RentCharge


def _arrears(ctx, payload):
    charges = [RentCharge(lease_id=str(c.get("lease_id", "")), tenant_id=str(payload.get("tenant_id", "")),
                          due_date=c.get("due_date"), amount=money(c.get("amount", 0)),
                          paid_amount=money(c.get("paid_amount", 0)))
               for c in payload.get("charges", [])]
    return {"ok": True, **arrears(charges, payload.get("as_of"))}


HANDLERS = {"arrears": _arrears}
