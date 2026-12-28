"""Odoo adapter (JSON-RPC, ``account.move``).

Credentials (environment variables, see :meth:`from_env`):
- ``ABU_ALI_ODOO_BASE_URL`` e.g. ``https://company.odoo.com`` (no trailing path)
- ``ABU_ALI_ODOO_DB`` — database name (required for Odoo Online; for a
  self-hosted single-DB instance use its db name)
- ``ABU_ALI_ODOO_USERNAME`` — login email/user
- ``ABU_ALI_ODOO_PASSWORD`` — Odoo accepts a user API key here (recommended:
  create a dedicated read-only integration user, see docs/ERP_ADAPTERS.md)

Flow per fetch: ``common.authenticate`` (cached as ``uid``) →
``object.execute_kw(search_read)`` on ``account.move`` for the period →
``res.partner`` lookup for VAT numbers → optional ``account.move.line`` +
``account.tax`` lookup to classify exempt vs zero-rated lines. If the line
lookup fails (older Odoo versions), classification falls back to the
invoice-level amounts — the adapter degrades instead of failing the fetch.

``move_type`` mapping: ``out_invoice``→sales, ``out_refund``→sales credit
note, ``in_invoice``→purchases, ``in_refund``→purchases credit note.
Validate against your Odoo version's sandbox/staging DB before production.
"""

from __future__ import annotations

import os
from datetime import date
from decimal import Decimal

from ..models import Classification, Direction, DocType, Invoice, money
from .base import (
    AdapterConfigError, AdapterRequestError, BaseErpAdapter, HttpTransport,
    parse_flexible_date, parse_money, require_env,
)

_MOVE_TYPES = {
    "out_invoice": (Direction.SALES, DocType.INVOICE),
    "out_refund": (Direction.SALES, DocType.CREDIT_NOTE),
    "in_invoice": (Direction.PURCHASES, DocType.INVOICE),
    "in_refund": (Direction.PURCHASES, DocType.CREDIT_NOTE),
}


class OdooAdapter(BaseErpAdapter):
    source_name = "odoo"

    def __init__(self, base_url: str | None = None, db: str | None = None,
                 username: str | None = None, password: str | None = None,
                 uid: int | None = None, transport: HttpTransport | None = None):
        super().__init__(transport)
        self.base_url = (base_url or os.environ.get("ABU_ALI_ODOO_BASE_URL", "")).strip().rstrip("/")
        self.db = (db or os.environ.get("ABU_ALI_ODOO_DB", "")).strip()
        self.username = (username or os.environ.get("ABU_ALI_ODOO_USERNAME", "")).strip()
        self.password = password if password is not None else os.environ.get("ABU_ALI_ODOO_PASSWORD", "")
        self.uid = uid

    @classmethod
    def from_env(cls, transport: HttpTransport | None = None) -> "OdooAdapter":
        return cls(
            base_url=require_env("ABU_ALI_ODOO_BASE_URL", "Odoo base URL"),
            db=require_env("ABU_ALI_ODOO_DB", "Odoo database name"),
            username=require_env("ABU_ALI_ODOO_USERNAME", "Odoo login (integration user)"),
            password=require_env("ABU_ALI_ODOO_PASSWORD", "Odoo password or API key"),
            transport=transport)

    # -- JSON-RPC plumbing ----------------------------------------------------
    def _rpc(self, service: str, method: str, args: list) -> object:
        if not self.base_url or not self.db or not self.username or not self.password:
            raise AdapterConfigError(
                "OdooAdapter needs base_url/db/username/password "
                "(ABU_ALI_ODOO_BASE_URL, ABU_ALI_ODOO_DB, ABU_ALI_ODOO_USERNAME, "
                "ABU_ALI_ODOO_PASSWORD).")
        payload = self._post_json(
            f"{self.base_url}/jsonrpc",
            {"Content-Type": "application/json"},
            {"jsonrpc": "2.0", "method": "call",
             "params": {"service": service, "method": method, "args": args}, "id": 1})
        if isinstance(payload, dict) and payload.get("error"):
            raise AdapterRequestError(f"Odoo {service}.{method} error: {payload['error']}")
        return payload.get("result") if isinstance(payload, dict) else payload

    def _ensure_uid(self) -> int:
        if self.uid is None:
            uid = self._rpc("common", "authenticate",
                            [self.db, self.username, self.password, {}])
            if not uid:
                raise AdapterRequestError(
                    "Odoo authentication failed (check db/username/password or API key).")
            self.uid = int(uid)
        return self.uid

    def _execute_kw(self, model: str, method: str, args: list, kwargs: dict | None = None):
        params = [self.db, self._ensure_uid(), self.password, model, method, args]
        if kwargs:
            params.append(kwargs)
        return self._rpc("object", "execute_kw", params)

    def _search_read(self, model: str, domain: list, fields: list[str]) -> list[dict]:
        result = self._execute_kw(model, "search_read", [domain], {"fields": fields})
        return result if isinstance(result, list) else []

    # -- enrichment -------------------------------------------------------------
    def _partners(self, moves: list[dict]) -> dict[int, dict]:
        ids = sorted({m["partner_id"][0] for m in moves
                      if isinstance(m.get("partner_id"), (list, tuple)) and m["partner_id"]})
        if not ids:
            return {}
        rows = self._search_read("res.partner", [["id", "in", ids]], ["id", "name", "vat"])
        return {int(r["id"]): r for r in rows}

    def _line_classification(self, move_ids: list[int]) -> dict[int, Classification]:
        """Best-effort per-move classification from journal-item taxes."""
        try:
            lines = self._search_read("account.move.line",
                                      [["move_id", "in", move_ids]],
                                      ["move_id", "tax_ids"])
            tax_ids = sorted({tid for line in lines for tid in (line.get("tax_ids") or [])})
            taxes: dict[int, dict] = {}
            if tax_ids:
                taxes = {int(t["id"]): t for t in self._search_read(
                    "account.tax", [["id", "in", tax_ids]], ["id", "name", "amount"])}
        except (AdapterRequestError, KeyError, TypeError, ValueError):
            return {}
        by_move: dict[int, Classification] = {}
        for line in lines:
            move_ref = line.get("move_id")
            move_id = move_ref[0] if isinstance(move_ref, (list, tuple)) else move_ref
            move_taxes = [taxes.get(int(t)) for t in (line.get("tax_ids") or [])]
            move_taxes = [t for t in move_taxes if t]
            if not move_taxes:
                by_move.setdefault(int(move_id), Classification.EXEMPT)
                continue
            amounts = [parse_money(t.get("amount")) for t in move_taxes]
            names = " ".join(str(t.get("name") or "") for t in move_taxes).lower()
            if any(a > 0 for a in amounts):
                by_move[int(move_id)] = Classification.TAXABLE
            elif "exempt" in names or "معف" in names:
                by_move[int(move_id)] = Classification.EXEMPT
            elif "zero" in names or "صفر" in names or "export" in names:
                by_move[int(move_id)] = Classification.ZERO_RATED
            else:
                by_move.setdefault(int(move_id), Classification.EXEMPT)
        return by_move

    # -- mapping ------------------------------------------------------------------
    def fetch_invoices(self, period_start: date, period_end: date) -> list[Invoice]:
        domain = [["invoice_date", ">=", period_start.isoformat()],
                  ["invoice_date", "<=", period_end.isoformat()],
                  ["move_type", "in", sorted(_MOVE_TYPES)]]
        moves = self._search_read(
            "account.move", domain,
            ["name", "move_type", "invoice_date", "partner_id",
             "amount_untaxed", "amount_tax", "amount_total", "currency_id"])
        if not moves:
            return []
        partners = self._partners(moves)
        classifications = self._line_classification([int(m["id"]) for m in moves if m.get("id")])

        invoices: list[Invoice] = []
        for move in moves:
            direction, doc_type = _MOVE_TYPES[move["move_type"]]
            partner_ref = move.get("partner_id") or []
            partner_name = partner_ref[1] if isinstance(partner_ref, (list, tuple)) and len(partner_ref) > 1 else ""
            partner = partners.get(int(partner_ref[0])) if partner_ref else None
            vat = parse_money(move.get("amount_tax"))
            net = parse_money(move.get("amount_untaxed"))
            total = parse_money(move.get("amount_total"))
            currency_ref = move.get("currency_id")
            currency = (currency_ref[1] if isinstance(currency_ref, (list, tuple))
                        and len(currency_ref) > 1 else "SAR")
            classification = classifications.get(
                int(move.get("id")), Classification.TAXABLE if vat > 0 else Classification.EXEMPT)
            invoices.append(Invoice(
                invoice_number=str(move.get("name") or move.get("id") or ""),
                direction=direction, doc_type=doc_type,
                invoice_date=parse_flexible_date(move.get("invoice_date"), "invoice_date"),
                counterparty_name=str((partner or {}).get("name") or partner_name or ""),
                counterparty_vat_number=(str(partner["vat"]) if partner and partner.get("vat") else None),
                net_amount=money(net), vat_amount=money(vat), total_amount=money(total),
                tax_code="STD15" if classification is Classification.TAXABLE else None,
                classification=classification,
                currency=str(currency or "SAR")))
        return invoices
