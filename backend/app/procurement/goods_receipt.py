"""Goods receipt against a PO (quantities cannot exceed ordered by default)."""
from __future__ import annotations
from decimal import Decimal

from ..core.errors import ValidationAppError


def receive(po, receipt_lines: list[dict], allow_over_receipt: bool = False) -> dict:
    ordered = {str(l.get("item", "")): Decimal(str(l.get("qty", 0))) for l in po.lines or []}
    findings = []
    for line in receipt_lines or []:
        item = str(line.get("item", ""))
        received = Decimal(str(line.get("qty_received", 0)))
        if received < 0:
            raise ValidationAppError("Received quantity cannot be negative")
        if not allow_over_receipt and item in ordered and received > ordered[item]:
            findings.append({"code": "OVER_RECEIPT", "item": item,
                             "ordered": str(ordered[item]), "received": str(received)})
    po.status = "received"
    return {"po_id": po.id, "lines": receipt_lines, "findings": findings,
            "accepted": not findings}
