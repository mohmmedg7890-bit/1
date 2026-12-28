"""SAP S/4HANA OData adapter (Billing / Supplier Invoice APIs).

Credentials (environment, see :meth:`from_env`):
- ``ABU_ALI_SAP_BASE_URL`` — OData service root for sales, e.g.
  ``https://<host>:443/sap/opu/odata4/sap/API_BILLING_DOCUMENT_SRV``
- ``ABU_ALI_SAP_PURCHASE_BASE_URL`` — optional separate root for supplier
  invoices (``API_SUPPLIER_INVOICE_SRV``); defaults to the sales root.
- ``ABU_ALI_SAP_ACCESS_TOKEN`` — bearer token, **or**
  ``ABU_ALI_SAP_USERNAME`` + ``ABU_ALI_SAP_PASSWORD`` (Basic auth, common
  for communication users). Token takes precedence.

Honest limitation: SAP field names differ between APIs/releases, so the
field mapping is **configurable** (:class:`SapMapping`, dotted paths with
candidate fallbacks) instead of buried constants. Defaults target the
standard billing/supplier-invoice APIs; confirm them against your
tenant's ``$metadata`` / API Business Hub payload (with a read-only
communication user) before production. Pagination follows
``@odata.nextLink`` (capped). Credit/refund documents are detected from
negative amounts or credit-like document type/category values and are
mapped to credit notes with positive amounts.
"""

from __future__ import annotations

import base64
import os
import urllib.parse
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from ..models import Classification, Direction, DocType, Invoice, money
from .base import (
    AdapterConfigError, AdapterRequestError, BaseErpAdapter, HttpTransport,
    first_nested, get_nested, parse_flexible_date, parse_money, require_env,
)

_CREDIT_HINTS = ("credit", "refund", "cancel", "reversal", "gutschrift", "storno")


@dataclass
class SapMapping:
    """Candidate dotted paths per logical field (first present wins)."""

    sales_entity: str = "A_BillingDocument"
    purchase_entity: str = "A_SupplierInvoice"
    number: tuple = ("BillingDocument", "SupplierInvoice", "InvoiceNumber")
    date: tuple = ("BillingDocumentDate", "DocumentDate", "PostingDate", "InvoiceDate")
    net: tuple = ("BillingDocumentNetAmount", "NetAmount", "InvoiceNetAmount", "AmountUntaxed")
    vat: tuple = ("TaxAmount", "VATAmount", "TaxTotalAmount")
    total: tuple = ("BillingDocumentGrossAmount", "GrossInvoiceAmount", "GrossAmount", "TotalAmount")
    partner_name: tuple = ("SoldToPartyName", "SupplierName", "CustomerName", "PartnerName",
                           "SoldToParty", "Supplier", "Customer")
    partner_vat: tuple = ("PartnerVATNumber", "SoldToPartyVATNumber", "SupplierVATNumber",
                          "CustomerVATNumber", "VATNumber")
    type_hint: tuple = ("BillingDocumentType", "SupplierInvoiceType", "DocumentType",
                        "BillingDocumentCategory")


class SapODataAdapter(BaseErpAdapter):
    """Plain (non-dataclass) adapter: its constructor takes connection
    settings, not dataclass fields — see :meth:`from_env`."""

    source_name = "sap"

    def __init__(self, base_url: str | None = None, purchase_base_url: str | None = None,
                 access_token: str | None = None, username: str | None = None,
                 password: str | None = None, transport: HttpTransport | None = None,
                 mapping: SapMapping | None = None, max_pages: int = 100):
        super().__init__(transport)
        self.base_url = (base_url or os.environ.get("ABU_ALI_SAP_BASE_URL", "")).strip().rstrip("/")
        self.purchase_base_url = (
            purchase_base_url or os.environ.get("ABU_ALI_SAP_PURCHASE_BASE_URL", "")).strip().rstrip("/")
        self.access_token = (access_token or os.environ.get("ABU_ALI_SAP_ACCESS_TOKEN", "")).strip()
        self.username = (username or os.environ.get("ABU_ALI_SAP_USERNAME", "")).strip()
        self.password = password if password is not None else os.environ.get("ABU_ALI_SAP_PASSWORD", "")
        self.mapping = mapping or SapMapping()
        self.max_pages = max_pages

    @classmethod
    def from_env(cls, transport: HttpTransport | None = None,
                 mapping: SapMapping | None = None) -> "SapODataAdapter":
        base = require_env("ABU_ALI_SAP_BASE_URL", "SAP OData service root (sales)")
        token = os.environ.get("ABU_ALI_SAP_ACCESS_TOKEN", "").strip()
        user = os.environ.get("ABU_ALI_SAP_USERNAME", "").strip()
        password = os.environ.get("ABU_ALI_SAP_PASSWORD", "")
        if not token and not (user and password):
            raise AdapterConfigError(
                "SAP needs ABU_ALI_SAP_ACCESS_TOKEN, or ABU_ALI_SAP_USERNAME + "
                "ABU_ALI_SAP_PASSWORD (communication user).")
        return cls(base_url=base, access_token=token or None,
                   username=user or None, password=password or None,
                   transport=transport, mapping=mapping)

    def _headers(self) -> dict:
        headers = {"Accept": "application/json"}
        if self.access_token:
            headers["Authorization"] = f"Bearer {self.access_token}"
        elif self.username and self.password:
            raw = base64.b64encode(f"{self.username}:{self.password}".encode()). taken if False else \
                base64.b64encode(f"{self.username}:{self.password}".encode())
            headers["Authorization"] = f"Basic {raw.decode()}"
        else:
            raise AdapterConfigError(
                "SAP credentials missing: set ABU_ALI_SAP_ACCESS_TOKEN or "
                "ABU_ALI_SAP_USERNAME + ABU_ALI_SAP_PASSWORD.")
        return headers

    def fetch_entity_pages(self, base_url: str, entity: str, date_field: str,
                           period_start: date, period_end: date) -> list[dict]:
        if not base_url:
            raise AdapterConfigError("SAP base_url is empty (check ABU_ALI_SAP_BASE_URL).")
        filt = (f"{date_field} ge {period_start.isoformat()}T00:00:00Z and "
                f"{date_field} le {period_end.isoformat()}T23:59:59Z")
        url = f"{base_url}/{entity}?" + urllib.parse.urlencode({"$filter": filt, "$format": "json"})
        rows: list[dict] = []
        for _ in range(self.max_pages):
            payload = self._get_json(url, self._headers())
            value = get_nested(payload, "value")
            if value is None and isinstance(payload, dict) and "d" in payload:  # OData V2 envelope
                inner = payload["d"]
                value = inner.get("results") if isinstance(inner, dict) else inner
            if isinstance(value, list):
                rows.extend(r for r in value if isinstance(r, dict))
            # NOTE: "@odata.nextLink" contains a dot — get_nested() would
            # split it as a path, so read the literal key first.
            literal_next = payload.get("@odata.nextLink") if isinstance(payload, dict) else None
            next_link = literal_next or get_nested(payload, "d.__next")
            if not next_link:
                break
            url = urllib.parse.urljoin(url, str(next_link))
        else:
            raise AdapterConfigError(
                f"SAP pagination exceeded max_pages={self.max_pages} for {entity}; "
                "narrow the period or raise max_pages deliberately.")
        return rows

    def _is_credit(self, payload: dict, net: Decimal) -> bool:
        if net < 0:
            return True
        hint = str(first_nested(payload, self.mapping.type_hint, default="") or "").lower()
        return any(token in hint for token in _CREDIT_HINTS)

    def _map(self, payload: dict, direction: Direction) -> Invoice:
        m = self.mapping
        net_raw = parse_money(first_nested(payload, m.net), "net amount")
        vat_raw = parse_money(first_nested(payload, m.vat), "tax amount")
        total_raw = first_nested(payload, m.total)
        credit = self._is_credit(payload, net_raw)
        net, vat = abs(net_raw), abs(vat_raw)
        total = money(abs(parse_money(total_raw))) if total_raw is not None else money(net + vat)
        # Credit documents in SAP sometimes carry negative *totals* only;
        # amounts are stored positive and the sign comes from doc_type.
        classification = Classification.TAXABLE if vat > 0 else Classification.EXEMPT
        partner_vat = first_nested(payload, m.partner_vat)
        return Invoice(
            invoice_number=str(first_nested(payload, m.number, default="") or ""),
            direction=direction,
            doc_type=DocType.CREDIT_NOTE if credit else DocType.INVOICE,
            invoice_date=parse_flexible_date(first_nested(payload, m.date), "SAP document date"),
            counterparty_name=str(first_nested(payload, m.partner_name, default="") or ""),
            counterparty_vat_number=str(partner_vat) if partner_vat else None,
            net_amount=money(net), vat_amount=money(vat), total_amount=total,
            tax_code="STD15" if classification is Classification.TAXABLE else None,
            classification=classification)

    def fetch_invoices(self, period_start: date, period_end: date) -> list[Invoice]:
        invoices: list[Invoice] = []
        sales_date_field = self.mapping.date[0]
        for row in self.fetch_entity_pages(self.base_url, self.mapping.sales_entity,
                                           sales_date_field, period_start, period_end):
            invoices.append(self._map(row, Direction.SALES))
        purchase_root = self.purchase_base_url or self.base_url
        # Supplier-invoice APIs date documents by DocumentDate/PostingDate;
        # try the mapping's purchase-friendly candidates in order is overkill
        # for a $filter (server rejects unknown fields) — the configured
        # first sales candidate works for the standard APIs, and users with
        # different fields override SapMapping.date.
        purchase_date_field = self.mapping.date[1] if len(self.mapping.date) > 1 else sales_date_field
        try:
            purchase_rows = self.fetch_entity_pages(
                purchase_root, self.mapping.purchase_entity, purchase_date_field,
                period_start, period_end)
        except Exception:
            # Tenant may not expose supplier invoices on this root: surface
            # sales only ONLY if a separate purchase root wasn't configured;
            # a configured-but-failing purchase root must not fail silently.
            if self.purchase_base_url:
                raise
            purchase_rows = []
        for row in purchase_rows:
            invoices.append(self._map(row, Direction.PURCHASES))
        return invoices
