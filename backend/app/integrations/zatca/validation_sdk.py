"""Local FATOORA validation mirror (structural + BR-KSA format checks).

Delegates VAT-number format to the shared core validator so there is one
definition of a valid-format Saudi VAT number in the codebase."""
from __future__ import annotations
import xml.etree.ElementTree as ET

from ...core.errors import ValidationAppError


def _find_text(root, tag_suffix: str) -> str:
    for elem in root.iter():
        if elem.tag.endswith(tag_suffix) and elem.text:
            return elem.text.strip()
    return ""


def validate_invoice_xml(xml_bytes: bytes) -> list[str]:
    findings = []
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as exc:
        return [f"XML parse error: {exc}"]
    invoice_id = _find_text(root, "}ID")
    if not invoice_id:
        findings.append("Missing invoice ID")
    supplier_vat = ""
    for elem in root.iter():
        if elem.tag.endswith("}AccountingSupplierParty"):
            supplier_vat = _find_text(elem, "}ID")
            break
    if not supplier_vat:
        findings.append("Missing supplier VAT number")
    else:
        from abu_ali_tax.validation import validate_sa_vat_number
        result = validate_sa_vat_number(supplier_vat)
        if not result.valid:
            findings.append(f"Supplier VAT format invalid: {'; '.join(result.errors)}")
    return findings


def assert_valid(xml_bytes: bytes) -> None:
    findings = validate_invoice_xml(xml_bytes)
    if findings:
        raise ValidationAppError("Invoice failed local FATOORA validation: " + "; ".join(findings),
                                 "فشلت الفاتورة في التحقق المحلي")
