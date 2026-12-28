"""Invoice validation delegating to the tested tax core (abu_ali_tax)."""
from __future__ import annotations

from ..core.money import money as _money  # noqa: F401  (kept for callers)


def validate_document(invoice) -> list[dict]:
    """invoice: abu_ali_tax Invoice. Returns finding dicts (code/message)."""
    findings = []
    try:
        from abu_ali_tax.validation import validate_sa_vat_number
    except ImportError:
        return [{"code": "VALIDATOR_UNAVAILABLE", "message": "abu_ali_tax core not importable"}]
    if invoice.counterparty_vat_number:
        result = validate_sa_vat_number(invoice.counterparty_vat_number)
        if not result.valid:
            findings.append({"code": "INVALID_VAT_NUMBER",
                             "message": "; ".join(result.errors),
                             "invoice_number": invoice.invoice_number})
    if invoice.net_amount < 0 or invoice.vat_amount < 0:
        findings.append({"code": "NEGATIVE_AMOUNT", "message": "Negative amounts belong on credit notes",
                         "invoice_number": invoice.invoice_number})
    expected_total = _money(invoice.net_amount + invoice.vat_amount)
    if expected_total != _money(invoice.total_amount):
        findings.append({"code": "AMOUNT_MISMATCH",
                         "message": f"net+vat={expected_total} != total={invoice.total_amount}",
                         "invoice_number": invoice.invoice_number})
    return findings
