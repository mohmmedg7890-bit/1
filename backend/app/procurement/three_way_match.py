"""Three-way match: PO vs goods receipt vs supplier invoice (tolerances explicit)."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import ZERO, money


def match(po, receipt_lines: list[dict], invoice_lines: list[dict],
          qty_tolerance_pct: Decimal = Decimal("0"), price_tolerance_pct: Decimal = Decimal("0")) -> dict:
    findings = []
    ordered = {str(l.get("item", "")): l for l in po.lines or []}
    received = {str(l.get("item", "")): Decimal(str(l.get("qty_received", 0))) for l in receipt_lines or []}
    for inv_line in invoice_lines or []:
        item = str(inv_line.get("item", ""))
        inv_qty = Decimal(str(inv_line.get("qty", 0)))
        inv_price = money(inv_line.get("unit_price", 0))
        po_line = ordered.get(item)
        if po_line is None:
            findings.append({"code": "UNORDERED_ITEM", "item": item})
            continue
        po_qty = Decimal(str(po_line.get("qty", 0)))
        po_price = money(po_line.get("unit_price", 0))
        recv_qty = received.get(item, ZERO)
        if recv_qty < inv_qty:
            findings.append({"code": "INVOICE_EXCEEDS_RECEIPT", "item": item,
                             "received": str(recv_qty), "invoiced": str(inv_qty)})
        if po_qty:
            qty_diff_pct = abs(inv_qty - po_qty) / po_qty * Decimal("100")
            if qty_diff_pct > Decimal(str(qty_tolerance_pct)):
                findings.append({"code": "QTY_MISMATCH", "item": item, "po_qty": str(po_qty),
                                 "invoice_qty": str(inv_qty)})
        if po_price:
            price_diff_pct = abs(inv_price - po_price) / po_price * Decimal("100")
            if price_diff_pct > Decimal(str(price_tolerance_pct)):
                findings.append({"code": "PRICE_MISMATCH", "item": item,
                                 "po_price": str(po_price), "invoice_price": str(inv_price)})
    return {"matched": not findings, "findings": findings,
            "note": "Findings block payment approval until resolved by a reviewer."}
