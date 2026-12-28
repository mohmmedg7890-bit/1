"""Billing line/total validation (independent recomputation)."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import ZERO, money


def validate_invoice(invoice, standard_rate: Decimal = Decimal("0.15")) -> list[str]:
    errors = []
    if not invoice.lines:
        errors.append("Invoice has no lines")
    totals = invoice.totals(standard_rate)
    recomputed_net = ZERO
    for i, line in enumerate(invoice.lines):
        if Decimal(line.quantity) <= 0:
            errors.append(f"Line {i+1}: quantity must be positive")
        if line.unit_price < 0:
            errors.append(f"Line {i+1}: unit price cannot be negative")
        recomputed_net = money(recomputed_net + line.net_amount)
    if recomputed_net != totals["net"]:
        errors.append(f"Net mismatch: lines {recomputed_net} vs totals {totals['net']}")
    if invoice.customer_vat and invoice.doc_type == "invoice":
        # format-only check delegated to the tax core when available
        try:
            from abu_ali_tax.validation import is_valid_sa_vat_number
            if not is_valid_sa_vat_number(invoice.customer_vat):
                errors.append("Customer VAT number format invalid (15 digits, 3...3)")
        except ImportError:
            pass
    return errors
