"""Phase 1 — data collection adapters (جمع البيانات).

Supported sources today: CSV and JSON exports from the ERP/accounting
system, e-invoicing (FATOORA) exports, and bank-statement CSVs. Headers
may be English or Arabic. An ERP API adapter implements the same
:class:`InvoiceSource` protocol — credentials must come from the
environment/secret store, never hardcoded (see :class:`ErpApiSource`).

CSV is an interchange format, not a system of record: amounts are parsed
as ``Decimal``, dates must be unambiguous (``YYYY-MM-DD`` preferred).
"""

from __future__ import annotations

import csv
import json
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Protocol

from .models import BankTransaction, Classification, Direction, DocType, Invoice

_HEADER_MAP = {
    "invoice_number": ("invoice_number", "invoice_no", "invoice no", "number",
                       "رقم الفاتورة", "رقم_الفاتورة", "الفاتورة"),
    "direction": ("direction", "الاتجاه", "النوع"),
    "doc_type": ("doc_type", "document_type", "نوع المستند", "نوع_المستند"),
    "date": ("date", "invoice_date", "التاريخ", "تاريخ الفاتورة"),
    "counterparty_name": ("counterparty_name", "customer", "supplier", "name",
                          "العميل", "المورد", "الاسم", "اسم العميل", "اسم المورد"),
    "counterparty_vat_number": ("counterparty_vat_number", "vat_number", "tax_number",
                                "الرقم الضريبي", "الرقم الضريبي للعميل", "الرقم الضريبي للمورد"),
    "net_amount": ("net_amount", "net", "subtotal", "الصافي", "قبل الضريبة", "المبلغ قبل الضريبة"),
    "vat_amount": ("vat_amount", "vat", "tax_amount", "الضريبة", "قيمة الضريبة"),
    "total_amount": ("total_amount", "total", "الإجمالي", "المبلغ الإجمالي"),
    "tax_code": ("tax_code", "tax_category", "كود الضريبة", "التصنيف الضريبي"),
    "classification": ("classification", "classification_ar", "التصنيف"),
    "fatoora_uuid": ("fatoora_uuid", "uuid", "fatoora_uudi"),
    "currency": ("currency", "العملة"),
}
_REVERSE_HEADERS = {alias: canonical for canonical, aliases in _HEADER_MAP.items() for alias in aliases}

_DIRECTION_ALIASES = {
    "sales": Direction.SALES, "sale": Direction.SALES, "مبيعات": Direction.SALES,
    "فاتورة مبيعات": Direction.SALES,
    "purchases": Direction.PURCHASES, "purchase": Direction.PURCHASES,
    "مشتريات": Direction.PURCHASES, "فاتورة مشتريات": Direction.PURCHASES,
}
_CLASSIFICATION_ALIASES = {
    "taxable": Classification.TAXABLE, "خاضعة": Classification.TAXABLE,
    "خاضعة للضريبة": Classification.TAXABLE,
    "exempt": Classification.EXEMPT, "معفاة": Classification.EXEMPT, "معفي": Classification.EXEMPT,
    "zero_rated": Classification.ZERO_RATED, "zero": Classification.ZERO_RATED,
    "صفرية": Classification.ZERO_RATED, "خاضعة بنسبة صفر": Classification.ZERO_RATED,
}
_DOCTYPE_ALIASES = {
    "invoice": DocType.INVOICE, "فاتورة": DocType.INVOICE,
    "credit_note": DocType.CREDIT_NOTE, "credit note": DocType.CREDIT_NOTE,
    "إشعار دائن": DocType.CREDIT_NOTE,
    "debit_note": DocType.DEBIT_NOTE, "إشعار مدين": DocType.DEBIT_NOTE,
}


def _normalize_row(row: dict) -> dict:
    out = {}
    for key, value in row.items():
        if key is None:
            continue
        canonical = _REVERSE_HEADERS.get(str(key).strip().lower(), str(key).strip().lower())
        out[canonical] = value.strip() if isinstance(value, str) else value
    return out


def parse_decimal(raw, field_name: str = "amount") -> Decimal:
    if raw is None or raw == "":
        return Decimal("0")
    text = str(raw).replace(",", "").replace("٬", "").replace("SAR", "").replace("ر.س", "").strip()
    try:
        return Decimal(text)
    except InvalidOperation as exc:
        raise ValueError(f"Cannot parse {field_name} value {raw!r} as a decimal amount") from exc


def parse_date(raw) -> date:
    text = str(raw).strip()
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Cannot parse date {raw!r}; use YYYY-MM-DD (preferred) or DD/MM/YYYY")


def row_to_invoice(row: dict, default_direction: Direction | None = None) -> Invoice:
    r = _normalize_row(row)

    direction_raw = str(r.get("direction") or "").strip().lower()
    if direction_raw in _DIRECTION_ALIASES:
        direction = _DIRECTION_ALIASES[direction_raw]
    elif default_direction is not None:
        direction = default_direction
    else:
        raise ValueError(
            f"Row {r.get('invoice_number')!r}: missing/unknown direction "
            f"{direction_raw!r}; use sales/purchases (مبيعات/مشتريات) or a default_direction.")

    cls_raw = str(r.get("classification") or "").strip().lower()
    classification = _CLASSIFICATION_ALIASES.get(cls_raw) if cls_raw else None

    doc_raw = str(r.get("doc_type") or "").strip().lower()
    doc_type = _DOCTYPE_ALIASES.get(doc_raw, DocType.INVOICE) if doc_raw else DocType.INVOICE

    return Invoice(
        invoice_number=str(r["invoice_number"]),
        direction=direction,
        invoice_date=parse_date(r["date"]),
        counterparty_name=str(r.get("counterparty_name") or ""),
        counterparty_vat_number=r.get("counterparty_vat_number") or None,
        net_amount=parse_decimal(r.get("net_amount"), "net_amount"),
        vat_amount=parse_decimal(r.get("vat_amount"), "vat_amount"),
        total_amount=(parse_decimal(r["total_amount"], "total_amount")
                      if r.get("total_amount") not in (None, "") else None),
        tax_code=r.get("tax_code") or None,
        classification=classification,
        doc_type=doc_type,
        currency=str(r.get("currency") or "SAR"),
        fatoora_uuid=r.get("fatoora_uuid") or None,
    )


def load_invoices_csv(path: str | Path, default_direction: Direction | None = None) -> list[Invoice]:
    with Path(path).open(newline="", encoding="utf-8-sig") as fh:
        return [row_to_invoice(r, default_direction) for r in csv.DictReader(fh)]


def load_invoices_json(path: str | Path, default_direction: Direction | None = None) -> list[Invoice]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = data["invoices"] if isinstance(data, dict) else data
    return [row_to_invoice(r, default_direction) for r in rows]


def load_bank_transactions_csv(path: str | Path) -> list[BankTransaction]:
    with Path(path).open(newline="", encoding="utf-8-sig") as fh:
        out = []
        for raw in csv.DictReader(fh):
            r = {str(k).strip().lower(): (v.strip() if isinstance(v, str) else v)
                 for k, v in raw.items() if k}
            out.append(BankTransaction(
                txn_date=parse_date(r["date"] if "date" in r else r["التاريخ"]),
                description=str(r.get("description") or r.get("البيان") or ""),
                amount=parse_decimal(r.get("amount") or r.get("المبلغ"), "amount"),
                reference=r.get("reference") or r.get("المرجع") or None,
                balance_after=(parse_decimal(r["balance"], "balance")
                               if r.get("balance") not in (None, "") else None),
            ))
        return out


class InvoiceSource(Protocol):
    """Adapter contract for Phase-1 sources (ERP / FATOORA / files)."""

    def fetch_invoices(self, period_start: date, period_end: date) -> list[Invoice]: ...


class CsvInvoiceSource:
    def __init__(self, path: str | Path, default_direction: Direction | None = None):
        self.path, self.default_direction = path, default_direction

    def fetch_invoices(self, period_start: date, period_end: date) -> list[Invoice]:
        return [i for i in load_invoices_csv(self.path, self.default_direction)
                if period_start <= i.invoice_date <= period_end]


class JsonInvoiceSource:
    def __init__(self, path: str | Path, default_direction: Direction | None = None):
        self.path, self.default_direction = path, default_direction

    def fetch_invoices(self, period_start: date, period_end: date) -> list[Invoice]:
        return [i for i in load_invoices_json(self.path, self.default_direction)
                if period_start <= i.invoice_date <= period_end]


class ErpApiSource:
    """Live ERP API source — delegates to ``abu_ali_tax.adapters``.

    Usage::

        source = ErpApiSource("quickbooks")          # credentials from env
        source = ErpApiSource("sap", transport=...)  # tests / custom proxy
        invoices = source.fetch_invoices(start, end)

    Known names: ``quickbooks``/``qbo``, ``odoo``, ``sap``/``s4hana``,
    ``rest``/``generic``. See ``docs/ERP_ADAPTERS.md`` for the per-ERP
    environment variables and field mappings. (This class used to be a
    placeholder raising ``NotImplementedError``; the first positional
    argument was its base URL then — it is now the ERP name.)
    """

    def __init__(self, erp_name: str = "generic", transport=None, **options):
        self.erp_name = erp_name
        self.transport = transport
        self.options = options

    def fetch_invoices(self, period_start: date, period_end: date) -> list[Invoice]:
        from .adapters import create_erp_adapter  # lazy: avoids import cycle

        adapter = create_erp_adapter(self.erp_name, transport=self.transport, **self.options)
        return adapter.fetch_invoices(period_start, period_end)
