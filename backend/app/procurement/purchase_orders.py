"""Purchase orders with approval thresholds enforced before commitment."""
from __future__ import annotations
from decimal import Decimal

from ..core.errors import InvalidTransitionError, PermissionDeniedError
from ..core.money import money
from .models import PurchaseOrder


def approve(po: PurchaseOrder, approver: str, threshold: Decimal = Decimal("50000"),
            buyer: str = "") -> PurchaseOrder:
    if po.status != "draft":
        raise InvalidTransitionError(f"Cannot approve PO in status {po.status}")
    if buyer and str(approver) == str(buyer) and po.total() > money(threshold):
        raise PermissionDeniedError("POs above threshold need an approver other than the buyer")
    po.status = "approved"
    return po


def close(po: PurchaseOrder) -> PurchaseOrder:
    if po.status not in ("approved", "received"):
        raise InvalidTransitionError(f"Cannot close PO in status {po.status}")
    po.status = "closed"
    return po
