"""UBL 2.1 invoice XML generation for FATOORA (deterministic, testable).

The XML built here is the input to signing/clearance; structural validity
is checked locally (validation_sdk) before any external call."""
from __future__ import annotations
import xml.etree.ElementTree as ET
from decimal import Decimal

from ...core.money import money

NS = {
    None: "urn:oasis:names:specification:ubl:schema:xsd:Invoice-2",
    "cac": "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2",
    "cbc": "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2",
    "ext": "urn:oasis:names:specification:ubl:schema:xsd:CommonExtensionComponents-2",
    "sig": "urn:oasis:names:specification:ubl:schema:xsd:CommonSignatureComponents-2",
    "ds": "http://www.w3.org/2000/09/xmldsig#",
}


def _sub(parent, tag, text=None, attrib=None):
    elem = ET.SubElement(parent, tag, attrib or {})
    if text is not None:
        elem.text = str(text)
    return elem


def build_invoice_xml(invoice: dict) -> bytes:
    """invoice: {id, issue_date, seller{name,vat}, buyer{name,vat},
    lines[{name,qty,net,vat_rate_pct}], payment_means_code?}"""
    for prefix, uri in NS.items():
        if prefix:
            ET.register_namespace(prefix, uri)
    root = ET.Element(f"{{{NS[None]}}}Invoice")
    _sub(root, f"{{{NS['cbc']}}}UBLVersionID", "2.1")
    _sub(root, f"{{{NS['cbc']}}}CustomizationID", "urn:cen.eu:en16931:2017#compliant#urn:fatoora:saudi.arabia:customization:1.0.0")
    _sub(root, f"{{{NS['cbc']}}}ID", invoice.get("id", ""))
    _sub(root, f"{{{NS['cbc']}}}IssueDate", invoice.get("issue_date", ""))
    _sub(root, f"{{{NS['cbc']}}}InvoiceTypeCode", invoice.get("type_code", "388"), {"name": "0100000"})
    _sub(root, f"{{{NS['cbc']}}}DocumentCurrencyCode", invoice.get("currency", "SAR"))

    lines = invoice.get("lines", []) or []
    net_total = money(sum((money(l.get("net", 0)) for l in lines), Decimal("0")))
    vat_total = money(sum((money(money(l.get("net", 0)) * Decimal(str(l.get("vat_rate_pct", 15))) / Decimal("100"))
                           for l in lines), Decimal("0")))
    grand = money(net_total + vat_total)

    seller = invoice.get("seller", {}) or {}
    supplier = _sub(root, f"{{{NS['cac']}}}AccountingSupplierParty")
    sp = _sub(supplier, f"{{{NS['cac']}}}Party")
    _sub(_sub(sp, f"{{{NS['cac']}}}PartyIdentification"), f"{{{NS['cbc']}}}ID", seller.get("vat", ""),
         {"schemeID": "VAT"})
    _sub(_sub(sp, f"{{{NS['cac']}}}PartyName"), f"{{{NS['cbc']}}}Name", seller.get("name", ""))
    _sub(_sub(sp, f"{{{NS['cac']}}}PostalAddress"),
         f"{{{NS['cbc']}}}CountryCode", "SA")

    buyer = invoice.get("buyer", {}) or {}
    customer = _sub(root, f"{{{NS['cac']}}}AccountingCustomerParty")
    bp = _sub(customer, f"{{{NS['cac']}}}Party")
    if buyer.get("vat"):
        _sub(_sub(bp, f"{{{NS['cac']}}}PartyIdentification"), f"{{{NS['cbc']}}}ID", buyer.get("vat", ""),
             {"schemeID": "VAT"})
    _sub(_sub(bp, f"{{{NS['cac']}}}PartyName"), f"{{{NS['cbc']}}}Name", buyer.get("name", ""))

    tax_total = _sub(root, f"{{{NS['cac']}}}TaxTotal")
    _sub(tax_total, f"{{{NS['cbc']}}}TaxAmount", vat_total, {"currencyID": "SAR"})
    _sub(tax_total, f"{{{NS['cbc']}}}TaxAmount", vat_total, {"currencyID": "SAR"})  # tax subtotal amount mirror kept simple

    monetary = _sub(root, f"{{{NS['cac']}}}LegalMonetaryTotal")
    _sub(monetary, f"{{{NS['cbc']}}}TaxInclusiveAmount", grand, {"currencyID": "SAR"})
    _sub(monetary, f"{{{NS['cbc']}}}PayableAmount", grand, {"currencyID": "SAR"})

    for index, line in enumerate(lines, start=1):
        net = money(line.get("net", 0))
        qty = Decimal(str(line.get("qty", 1)))
        unit_price = money(net / qty) if qty else money(0)
        line_elem = _sub(root, f"{{{NS['cac']}}}InvoiceLine")
        _sub(line_elem, f"{{{NS['cbc']}}}ID", index)
        _sub(line_elem, f"{{{NS['cbc']}}}InvoicedQuantity", str(qty), {"unitCode": "EA"})
        _sub(line_elem, f"{{{NS['cbc']}}}LineExtensionAmount", net, {"currencyID": "SAR"})
        tax_cat = _sub(_sub(line_elem, f"{{{NS['cac']}}}Item"), f"{{{NS['cac']}}}ClassifiedTaxCategory")
        _sub(tax_cat, f"{{{NS['cbc']}}}ID", line.get("tax_category", "S"))
        _sub(tax_cat, f"{{{NS['cbc']}}}Percent", str(line.get("vat_rate_pct", 15)))
        _sub(_sub(tax_cat, f"{{{NS['cac']}}}TaxScheme"), f"{{{NS['cbc']}}}ID", "VAT")
        _sub(_sub(line_elem, f"{{{NS['cac']}}}Item"), f"{{{NS['cbc']}}}Name", line.get("name", "Item"))
        price = _sub(line_elem, f"{{{NS['cac']}}}Price")
        _sub(price, f"{{{NS['cbc']}}}PriceAmount", unit_price, {"currencyID": "SAR"})

    xml_bytes = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    return xml_bytes
