"""Field extraction heuristics for invoices (dates, VAT numbers, amounts).

Extracted values are candidates for human review — never auto-posted."""
from __future__ import annotations
import re
from datetime import date

from .models import ExtractedField

_VAT_RE = re.compile(r"\b\d{15}\b")
_AMOUNT_RE = re.compile(r"(\d{1,3}(?:,\d{3})*(?:\.\d{2})|\d+\.\d{2})")
_DATE_RE = re.compile(r"(\d{4}-\d{2}-\d{2}|\d{2}[/.]\d{2}[/.]\d{4})")


def extract_invoice_fields(text: str, source_ref: str = "") -> list[ExtractedField]:
    fields = []
    if not text:
        return fields
    vat = _VAT_RE.search(text)
    if vat:
        fields.append(ExtractedField("vat_number_candidate", vat.group(0), 0.9, source_ref))
    amounts = _AMOUNT_RE.findall(text)
    if amounts:
        fields.append(ExtractedField("largest_amount_candidate",
                                     max(amounts, key=lambda a: float(a.replace(",", ""))), 0.5, source_ref))
    date_match = _DATE_RE.search(text)
    if date_match:
        fields.append(ExtractedField("date_candidate", date_match.group(1), 0.5, source_ref))
    fields.append(ExtractedField("requires_human_review", "true", 1.0, source_ref))
    return fields
