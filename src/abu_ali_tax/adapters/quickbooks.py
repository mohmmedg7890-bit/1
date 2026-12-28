"""QuickBooks Online adapter (QBO Query API v3).

Credentials (environment variables, see :meth:`from_env`):
- ``ABU_ALI_QBO_ACCESS_TOKEN`` — OAuth2 access token (read-only company scope)
- ``ABU_ALI_QBO_REALM_ID`` — the company (realm) ID from the developer portal
- ``ABU_ALI_QBO_BASE_URL`` — optional, defaults to the production API host;
  point it at the sandbox host for testing.

Mapping (Invoice / CreditMemo → sales, Bill / VendorCredit → purchases):
``TotalAmt`` is the gross total; VAT comes from ``TxnTaxDetail.TotalTax``
and net is derived as ``TotalAmt − TotalTax`` when tax detail is present
(QBO company settings vary: some tenants run tax-exclusive lines, others
have no tax detail at all — then VAT is 0). Saudi VAT numbers are **not**
a standard QBO field, so the adapter only picks one up if the tenant
exposes it under a VAT/Tax-ID-like key; otherwise the invoice carries
``None`` and the engine's conservative rules apply (see docs/ERP_ADAPTERS.md).
Validate against a QBO sandbox company before production use.
"""

from __future__ import annotations

import urllib.parse
from datetime import date
from decimal import Decimal

from ..models import Classification, Direction, DocType, Invoice, money
from .base import (
    AdapterConfigError, BaseErpAdapter, HttpTransport, find_key_case_insensitive,
    get_nested, parse_flexible_date, parse_money, require_env,
)

_PROD_BASE = "https://quickbooks.api.intuit.com"

# (QBO object type, direction, doc_type)
_QUERY_TYPES = [
    ("Invoice", Direction.SALES, DocType.INVOICE),
    ("CreditMemo", Direction.SALES, DocType.CREDIT_NOTE),
    ("Bill", Direction.PURCHASES, DocType.INVOICE),
    ("VendorCredit", Direction.PURCHASES, DocType.CREDIT_NOTE),
]


class QuickBooksAdapter(BaseErpAdapter):
    source_name = "quickbooks"

    def __init__(self, realm_id: str | None = None, access_token: str | None = None,
                 transport: HttpTransport | None = None, base_url: str = _PROD_BASE,
                 classification_by_tax_code: dict[str, Classification] | None = None):
        super().__init__(transport)
        import os
        self.realm_id = (realm_id or os.environ.get("ABU_ALI_QBO_REALM_ID", "")).strip()
        self.access_token = (access_token or os.environ.get("ABU_ALI_QBO_ACCESS_TOKEN", "")).strip()
        self.base_url = (base_url or _PROD_BASE).rstrip("/")
        # QBO TaxCodeRef.value ids -> classification, for tenants whose tax
        # codes distinguish exempt vs zero-rated (both have 0 VAT).
        self.classification_by_tax_code = classification_by_tax_code or {}

    @classmethod
    def from_env(cls, transport: HttpTransport | None = None) -> "QuickBooksAdapter":
        import os
        return cls(
            realm_id=require_env("ABU_ALI_QBO_REALM_ID", "QBO company/realm ID"),
            access_token=require_env("ABU_ALI_QBO_ACCESS_TOKEN", "QBO OAuth2 access token"),
            transport=transport,
            base_url=os.environ.get("ABU_ALI_QBO_BASE_URL", "").strip() or _PROD_BASE)

    def _headers(self) -> dict:
        if not self.realm_id or not self.access_token:
            raise AdapterConfigError(
                "QuickBooksAdapter needs realm_id + access_token "
                "(ABU_ALI_QBO_REALM_ID / ABU_ALI_QBO_ACCESS_TOKEN).")
        return {"Authorization": f"Bearer {self.access_token}", "Accept": "application/json"}

    def _query(self, object_type: str, period_start: date, period_end: date) -> list[dict]:
        sql = (f"SELECT * FROM {object_type} WHERE TxnDate >= '{period_start.isoformat()}' "
               f"AND TxnDate <= '{period_end.isoformat()}'")
        url = (f"{self.base_url}/v3/{urllib.parse.quote(self.realm_id, safe='')}/query?"
               + urllib.parse.urlencode({"query": sql, "minorversion": "65"}))
        payload = self._get_json(url, self._headers())
        rows = get_nested(payload, "QueryResponse", default={}) or {}
        result = rows.get(object_type) or []
        return result if isinstance(result, list) else [result]

    def _classification(self, payload: dict, vat: Decimal) -> Classification:
        for line in payload.get("Line") or []:
            tax_ref = get_nested(line, "TaxCodeRef.value")
            if tax_ref is not None and str(tax_ref) in self.classification_by_tax_code:
                return self.classification_by_tax_code[str(tax_ref)]
        return Classification.TAXABLE if vat > 0 else Classification.EXEMPT

    def _map(self, payload: dict, direction: Direction, doc_type: DocType) -> Invoice:
        total = parse_money(payload.get("TotalAmt"), "TotalAmt")
        vat = parse_money(get_nested(payload, "TxnTaxDetail.TotalTax"), "TxnTaxDetail.TotalTax")
        net = money(total - vat) if get_nested(payload, "TxnTaxDetail.TotalTax") is not None \
            else money(total)
        ref_key = "CustomerRef" if direction is Direction.SALES else "VendorRef"
        counterparty = (get_nested(payload, f"{ref_key}.name")
                        or find_key_case_insensitive(payload.get(ref_key), ("name",))
                        or "")
        vat_number = (
            find_key_case_insensitive(payload, ("vatnumber", "vat_number", "vatno"))
            or find_key_case_insensitive(payload.get(ref_key), ("vat", "taxid"))
            or None)
        return Invoice(
            invoice_number=str(payload.get("DocNumber") or payload.get("Id") or ""),
            direction=direction,
            doc_type=doc_type,
            invoice_date=parse_flexible_date(payload.get("TxnDate"), "TxnDate"),
            counterparty_name=str(counterparty),
            counterparty_vat_number=str(vat_number) if vat_number else None,
            net_amount=net, vat_amount=money(vat), total_amount=money(total),
            tax_code="STD15" if vat > 0 else None,
            classification=self._classification(payload, vat),
            fatoora_uuid=(str(find_key_case_insensitive(payload, ("fatoora",))) or None)
            if find_key_case_insensitive(payload, ("fatoora",)) else None)

    def fetch_invoices(self, period_start: date, period_end: date) -> list[Invoice]:
        invoices: list[Invoice] = []
        for object_type, direction, doc_type in _QUERY_TYPES:
            for payload in self._query(object_type, period_start, period_end):
                invoices.append(self._map(payload, direction, doc_type))
        return invoices
