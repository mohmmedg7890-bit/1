"""Generic REST adapter for "any other ERP" with a JSON invoice endpoint.

Point it at the ERP's read-only documents endpoint, describe where each
logical field lives with dotted paths, and map the ERP's direction/type
vocabulary. Auth is a bearer token from the environment
``ABU_ALI_GENERIC_ERP_TOKEN`` (header name configurable).

Example (see docs/ERP_ADAPTERS.md for a full worked example)::

    adapter = GenericRestAdapter(
        endpoint_url="https://erp.example.com/api/v2/documents",
        items_path="data.items",
        mapping={"invoice_number": "doc_number", "date": "issued_at", ...},
        direction_values={"SALES": Direction.SALES, "PURCH": Direction.PURCHASES},
    )

``{start}`` / ``{end}`` placeholders in ``endpoint_url`` and in query
``params`` values are replaced with the ISO period dates. Pagination is
intentionally minimal: follow ``next_path`` in the response (dotted key
holding an absolute/relative URL) up to ``max_pages`` if configured.
"""

from __future__ import annotations

import os
import urllib.parse
from datetime import date

from ..models import Classification, Direction, DocType, Invoice, money
from .base import (
    AdapterConfigError, BaseErpAdapter, HttpTransport, get_nested,
    parse_flexible_date, parse_money, require_env,
)

# Logical field -> default dotted path in a "typical" documents payload.
DEFAULT_MAPPING = {
    "invoice_number": "invoice_number",
    "date": "invoice_date",
    "counterparty_name": "counterparty.name",
    "counterparty_vat_number": "counterparty.vat_number",
    "net_amount": "net_amount",
    "vat_amount": "vat_amount",
    "total_amount": "total_amount",
    "direction": "direction",
    "doc_type": "doc_type",
    "currency": "currency",
    "fatoora_uuid": "fatoora_uuid",
}

_DEFAULT_DIRECTIONS = {
    "sales": Direction.SALES, "sale": Direction.SALES, "out": Direction.SALES,
    "purchases": Direction.PURCHASES, "purchase": Direction.PURCHASES, "in": Direction.PURCHASES,
}
_DEFAULT_DOCTYPES = {
    "invoice": DocType.INVOICE, "credit_note": DocType.CREDIT_NOTE,
    "credit": DocType.CREDIT_NOTE, "debit_note": DocType.DEBIT_NOTE,
}
_DEFAULT_CLASSIFICATIONS = {
    "taxable": Classification.TAXABLE, "standard": Classification.TAXABLE,
    "exempt": Classification.EXEMPT, "zero_rated": Classification.ZERO_RATED,
    "zero": Classification.ZERO_RATED,
}


class GenericRestAdapter(BaseErpAdapter):
    source_name = "generic_rest"

    def __init__(self, endpoint_url: str | None = None, transport: HttpTransport | None = None,
                 access_token: str | None = None, auth_header: str = "Authorization",
                 auth_scheme: str = "Bearer", items_path: str = "",
                 mapping: dict | None = None,
                 direction_values: dict | None = None,
                 doc_type_values: dict | None = None,
                 classification_values: dict | None = None,
                 params: dict | None = None, next_path: str = "",
                 max_pages: int = 1, default_direction: Direction | None = None):
        super().__init__(transport)
        self.endpoint_url = (endpoint_url or os.environ.get("ABU_ALI_GENERIC_ERP_URL", "")).strip()
        self.access_token = (access_token if access_token is not None
                             else os.environ.get("ABU_ALI_GENERIC_ERP_TOKEN", "")).strip()
        self.auth_header = auth_header
        self.auth_scheme = auth_scheme
        self.items_path = items_path
        self.mapping = {**DEFAULT_MAPPING, **(mapping or {})}
        self.direction_values = {str(k).lower(): v for k, v in
                                 {**_DEFAULT_DIRECTIONS, **(direction_values or {})}.items()}
        self.doc_type_values = {str(k).lower(): v for k, v in
                                {**_DEFAULT_DOCTYPES, **(doc_type_values or {})}.items()}
        self.classification_values = {str(k).lower(): v for k, v in
                                      {**_DEFAULT_CLASSIFICATIONS, **(classification_values or {})}.items()}
        self.params = params or {}
        self.next_path = next_path
        self.max_pages = max(1, max_pages)
        self.default_direction = default_direction

    @classmethod
    def from_env(cls, transport: HttpTransport | None = None, **overrides) -> "GenericRestAdapter":
        return cls(
            endpoint_url=require_env("ABU_ALI_GENERIC_ERP_URL", "generic ERP documents endpoint"),
            access_token=require_env("ABU_ALI_GENERIC_ERP_TOKEN", "generic ERP bearer token"),
            transport=transport, **overrides)

    def _headers(self) -> dict:
        if not self.endpoint_url:
            raise AdapterConfigError(
                "GenericRestAdapter needs endpoint_url "
                "(ABU_ALI_GENERIC_ERP_URL or constructor argument).")
        headers = {"Accept": "application/json"}
        if self.access_token:
            value = f"{self.auth_scheme} {self.access_token}".strip()
            headers[self.auth_header] = value
        return headers

    def _period_url(self, period_start: date, period_end: date) -> str:
        url = self.endpoint_url.replace("{start}", period_start.isoformat()) \
                               .replace("{end}", period_end.isoformat())
        if self.params:
            query = {k: str(v).replace("{start}", period_start.isoformat())
                                  .replace("{end}", period_end.isoformat())
                     for k, v in self.params.items()}
            separator = "&" if "?" in url else "?"
            url = url + separator + urllib.parse.urlencode(query)
        return url

    def _map(self, payload: dict) -> Invoice:
        get = lambda field: get_nested(payload, self.mapping.get(field))  # noqa: E731

        direction_raw = str(get("direction") or "").strip().lower()
        direction = self.direction_values.get(direction_raw, self.default_direction)
        if direction is None:
            raise AdapterConfigError(
                f"Invoice {get('invoice_number')!r}: unknown/missing direction "
                f"{direction_raw!r}. Extend direction_values or set default_direction.")

        doc_raw = str(get("doc_type") or "invoice").strip().lower()
        doc_type = self.doc_type_values.get(doc_raw, DocType.INVOICE)

        cls_raw = str(get("classification") or "").strip().lower()
        classification = self.classification_values.get(cls_raw) if cls_raw else None

        net = parse_money(get("net_amount"), "net_amount")
        vat = parse_money(get("vat_amount"), "vat_amount")
        total_raw = get("total_amount")
        return Invoice(
            invoice_number=str(get("invoice_number") or ""),
            direction=direction, doc_type=doc_type,
            invoice_date=parse_flexible_date(get("date"), "invoice date"),
            counterparty_name=str(get("counterparty_name") or ""),
            counterparty_vat_number=(str(get("counterparty_vat_number"))
                                     if get("counterparty_vat_number") else None),
            net_amount=money(net), vat_amount=money(vat),
            total_amount=money(parse_money(total_raw)) if total_raw is not None else None,
            classification=classification,
            currency=str(get("currency") or "SAR"),
            fatoora_uuid=str(get("fatoora_uuid")) if get("fatoora_uuid") else None)

    def fetch_invoices(self, period_start: date, period_end: date) -> list[Invoice]:
        url = self._period_url(period_start, period_end)
        invoices: list[Invoice] = []
        for _ in range(self.max_pages):
            payload = self._get_json(url, self._headers())
            items = get_nested(payload, self.items_path) if self.items_path else payload
            if items is None:
                items = []
            if isinstance(items, dict):
                items = [items]
            invoices.extend(self._map(item) for item in items if isinstance(item, dict))
            if not self.next_path:
                break
            nxt = get_nested(payload, self.next_path)
            if not nxt:
                break
            url = urllib.parse.urljoin(url, str(nxt))
        return invoices
