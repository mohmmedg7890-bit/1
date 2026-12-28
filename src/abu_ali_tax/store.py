"""Persistence + audit log (Phase 5 — archiving / الأرشفة).

Two dialects behind one API (:class:`TaxStore`):

- **SQLite** (default, zero-install): ``TaxStore()`` / ``TaxStore("file.db")``.
- **PostgreSQL**: ``TaxStore.postgres(connection)`` with any DB-API 2.0
  connection (psycopg 3 / psycopg2 / pg8000), or
  ``TaxStore.postgres_dsn("postgresql://user:pass@host/db")`` which lazily
  imports psycopg/psycopg2. Credentials belong in the DSN's secret store /
  environment (``ABU_ALI_POSTGRES_DSN``), never in code.

Both implement the MVP subset of the reference schemas
(``db/schema.sql`` for SQLite, ``db/schema.postgres.sql`` for the full
production model). Placeholder style (``?`` vs ``%s``), ``RETURNING id``
vs ``lastrowid``, and DATE/NUMERIC result types are normalized internally
so engine/workflow code never changes between dialects.

Reconciliation: :meth:`TaxStore.find_bank_candidates` proposes bank lines
matching the expected settlement (sales → ``+total`` in, purchases →
``-total`` out) within a date window. Matches are only *recorded* on
human confirmation (:meth:`TaxStore.match_invoice_to_bank`).
"""

from __future__ import annotations

import os
import sqlite3
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from .engine import TaxCalculation
from .models import BankTransaction, Direction, DocType, Finding, Invoice, Classification

SQLITE_SCHEMA = """
CREATE TABLE IF NOT EXISTS invoices (
    id INTEGER PRIMARY KEY,
    invoice_number TEXT NOT NULL,
    direction TEXT NOT NULL CHECK (direction IN ('sales','purchases')),
    doc_type TEXT NOT NULL DEFAULT 'invoice',
    invoice_date TEXT NOT NULL,
    counterparty_name TEXT NOT NULL DEFAULT '',
    counterparty_vat_number TEXT,
    net_amount TEXT NOT NULL, vat_amount TEXT NOT NULL, total_amount TEXT NOT NULL,
    tax_code TEXT, classification TEXT NOT NULL,
    currency TEXT NOT NULL DEFAULT 'SAR',
    fatoora_uuid TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_inv_date_dir ON invoices(invoice_date, direction);
CREATE INDEX IF NOT EXISTS idx_inv_dup ON invoices(direction, invoice_number, counterparty_vat_number);
CREATE TABLE IF NOT EXISTS tax_returns (
    id INTEGER PRIMARY KEY,
    period_start TEXT NOT NULL, period_end TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'draft',
    output_vat TEXT NOT NULL, deductible_input_vat TEXT NOT NULL, net_vat_due TEXT NOT NULL,
    filing_reference TEXT, receipt_reference TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS tax_return_lines (
    id INTEGER PRIMARY KEY,
    tax_return_id INTEGER NOT NULL REFERENCES tax_returns(id),
    line_code TEXT NOT NULL, net_amount TEXT NOT NULL, vat_amount TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reviews (
    id INTEGER PRIMARY KEY,
    tax_return_id INTEGER NOT NULL REFERENCES tax_returns(id),
    actor TEXT NOT NULL, action TEXT NOT NULL, comment TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS risk_findings (
    id INTEGER PRIMARY KEY,
    tax_return_id INTEGER REFERENCES tax_returns(id),
    code TEXT NOT NULL, severity TEXT NOT NULL, message TEXT NOT NULL,
    invoice_number TEXT, resolved INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS bank_transactions (
    id INTEGER PRIMARY KEY,
    txn_date TEXT NOT NULL, description TEXT NOT NULL DEFAULT '',
    amount TEXT NOT NULL, reference TEXT, balance_after TEXT
);
CREATE TABLE IF NOT EXISTS invoice_bank_matches (
    id INTEGER PRIMARY KEY,
    invoice_id INTEGER NOT NULL REFERENCES invoices(id),
    bank_transaction_id INTEGER NOT NULL REFERENCES bank_transactions(id),
    matched_by TEXT NOT NULL, note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(invoice_id, bank_transaction_id)
);
CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY,
    action TEXT NOT NULL, entity_type TEXT NOT NULL, entity_id INTEGER,
    actor TEXT NOT NULL DEFAULT 'system', details TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""

# MVP subset mirroring SQLITE_SCHEMA with native PostgreSQL types.
# The full production model (companies, attachments, triggers, comments)
# lives in db/schema.postgres.sql — see docs/DATABASE_MODEL.md.
POSTGRES_SCHEMA = """
CREATE TABLE IF NOT EXISTS invoices (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    invoice_number TEXT NOT NULL,
    direction TEXT NOT NULL CHECK (direction IN ('sales','purchases')),
    doc_type TEXT NOT NULL DEFAULT 'invoice',
    invoice_date DATE NOT NULL,
    counterparty_name TEXT NOT NULL DEFAULT '',
    counterparty_vat_number TEXT,
    net_amount NUMERIC(15,2) NOT NULL, vat_amount NUMERIC(15,2) NOT NULL,
    total_amount NUMERIC(15,2) NOT NULL,
    tax_code TEXT, classification TEXT NOT NULL,
    currency TEXT NOT NULL DEFAULT 'SAR',
    fatoora_uuid TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_inv_date_dir ON invoices(invoice_date, direction);
CREATE INDEX IF NOT EXISTS idx_inv_dup ON invoices(direction, invoice_number, counterparty_vat_number);
CREATE TABLE IF NOT EXISTS tax_returns (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    period_start DATE NOT NULL, period_end DATE NOT NULL,
    status TEXT NOT NULL DEFAULT 'draft',
    output_vat NUMERIC(15,2) NOT NULL, deductible_input_vat NUMERIC(15,2) NOT NULL,
    net_vat_due NUMERIC(15,2) NOT NULL,
    filing_reference TEXT, receipt_reference TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS tax_return_lines (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tax_return_id BIGINT NOT NULL REFERENCES tax_returns(id),
    line_code TEXT NOT NULL, net_amount NUMERIC(15,2) NOT NULL, vat_amount NUMERIC(15,2) NOT NULL
);
CREATE TABLE IF NOT EXISTS reviews (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tax_return_id BIGINT NOT NULL REFERENCES tax_returns(id),
    actor TEXT NOT NULL, action TEXT NOT NULL, comment TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS risk_findings (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tax_return_id BIGINT REFERENCES tax_returns(id),
    code TEXT NOT NULL, severity TEXT NOT NULL, message TEXT NOT NULL,
    invoice_number TEXT, resolved BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS bank_transactions (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    txn_date DATE NOT NULL, description TEXT NOT NULL DEFAULT '',
    amount NUMERIC(15,2) NOT NULL, reference TEXT, balance_after NUMERIC(15,2)
);
CREATE TABLE IF NOT EXISTS invoice_bank_matches (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    invoice_id BIGINT NOT NULL REFERENCES invoices(id),
    bank_transaction_id BIGINT NOT NULL REFERENCES bank_transactions(id),
    matched_by TEXT NOT NULL, note TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE(invoice_id, bank_transaction_id)
);
CREATE TABLE IF NOT EXISTS audit_log (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    action TEXT NOT NULL, entity_type TEXT NOT NULL, entity_id BIGINT,
    actor TEXT NOT NULL DEFAULT 'system', details TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
"""


def _as_date(value) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value))


def _as_decimal(value) -> Decimal:
    return value if isinstance(value, Decimal) else Decimal(str(value))


class TaxStore:
    """SQLite store by default; PostgreSQL via :meth:`postgres`/:meth:`postgres_dsn`."""

    def __init__(self, path: str | Path = ":memory:", *, dialect: str = "sqlite",
                 connection=None):
        self.dialect = dialect
        self._owns_connection = connection is None
        if dialect == "sqlite":
            if connection is not None:
                raise ValueError("sqlite dialect does not take a connection argument")
            self._conn = sqlite3.connect(str(path))
            self._conn.row_factory = sqlite3.Row
            self._conn.execute("PRAGMA foreign_keys = ON")
            self._conn.executescript(SQLITE_SCHEMA)
        elif dialect == "postgres":
            if connection is None:
                raise ValueError("postgres dialect needs a DB-API connection; "
                                 "use TaxStore.postgres(conn) or TaxStore.postgres_dsn(dsn)")
            self._conn = connection
            self._init_postgres_schema()
        else:
            raise ValueError(f"Unknown dialect {dialect!r}; expected 'sqlite' or 'postgres'")

    # -- constructors ---------------------------------------------------------
    @classmethod
    def postgres(cls, connection) -> "TaxStore":
        """Wrap an existing DB-API 2.0 PostgreSQL connection (caller owns it)."""
        return cls(dialect="postgres", connection=connection)

    @classmethod
    def postgres_dsn(cls, dsn: str | None = None) -> "TaxStore":
        """Connect via psycopg (v3) or psycopg2 using ``dsn``
        (default: env ``ABU_ALI_POSTGRES_DSN``). The returned store owns
        the connection and will close it on :meth:`close`."""
        import importlib

        dsn = (dsn or os.environ.get("ABU_ALI_POSTGRES_DSN", "")).strip()
        if not dsn:
            raise ValueError("PostgreSQL DSN missing: pass dsn or set ABU_ALI_POSTGRES_DSN.")
        last_error = None
        for module_name in ("psycopg", "psycopg2"):
            try:
                module = importlib.import_module(module_name)
                break
            except ImportError as exc:
                last_error = exc
        else:
            raise ImportError(
                "No PostgreSQL driver installed. Install one, e.g. "
                "`pip install 'psycopg[binary]'` (or psycopg2-binary), "
                "or pass your own DB-API connection to TaxStore.postgres(conn).") from last_error
        store = cls.postgres(module.connect(dsn))
        store._owns_connection = True
        return store

    def _init_postgres_schema(self) -> None:
        cursor = self._conn.cursor()
        for statement in POSTGRES_SCHEMA.split(";"):
            statement = statement.strip()
            if statement:
                cursor.execute(statement)
        self._conn.commit()

    def close(self) -> None:
        if self._owns_connection:
            self._conn.close()

    def __enter__(self) -> "TaxStore":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    # -- dialect plumbing -------------------------------------------------------
    @property
    def _is_postgres(self) -> bool:
        return self.dialect == "postgres"

    def _translate(self, sql: str) -> str:
        return sql.replace("?", "%s") if self._is_postgres else sql

    def _execute(self, sql: str, params=()):
        cursor = self._conn.cursor()
        cursor.execute(self._translate(sql), params)
        return cursor

    def _executemany(self, sql: str, seq) -> None:
        cursor = self._conn.cursor()
        cursor.executemany(self._translate(sql), seq)

    def _insert_returning_id(self, sql: str, params=()) -> int:
        cursor = self._conn.cursor()
        statement = sql.rstrip().rstrip(";")
        if self._is_postgres:
            cursor.execute(self._translate(statement + " RETURNING id"), params)
            row = self._fetchone_dict(cursor)
            return int(row["id"])
        cursor.execute(self._translate(statement), params)
        return int(cursor.lastrowid)

    @staticmethod
    def _rows_to_dicts(cursor, rows) -> list[dict]:
        columns = [d[0] for d in cursor.description] if cursor.description else []
        out = []
        for row in rows:
            if isinstance(row, dict):
                out.append(dict(row))
            elif hasattr(row, "keys"):  # sqlite3.Row and similar mappings
                out.append({key: row[key] for key in row.keys()})
            else:
                out.append(dict(zip(columns, row)))
        return out

    def _fetchone_dict(self, cursor) -> dict | None:
        row = cursor.fetchone()
        if row is None:
            return None
        return self._rows_to_dicts(cursor, [row])[0]

    def _fetchall_dicts(self, cursor) -> list[dict]:
        return self._rows_to_dicts(cursor, cursor.fetchall())

    def _date_param(self, value: date):
        return value if self._is_postgres else value.isoformat()

    def _amount_param(self, value: Decimal):
        return value if self._is_postgres else str(value)

    # -- audit --------------------------------------------------------------
    def log_audit(self, action: str, entity_type: str, entity_id: int | None,
                  actor: str = "system", details: str = "") -> None:
        self._execute(
            "INSERT INTO audit_log(action, entity_type, entity_id, actor, details) VALUES (?,?,?,?,?)",
            (action, entity_type, entity_id, actor, details))
        self._conn.commit()

    def list_audit(self) -> list[dict]:
        return self._fetchall_dicts(self._execute("SELECT * FROM audit_log ORDER BY id"))

    # -- invoices -------------------------------------------------------------
    def save_invoice(self, inv: Invoice, actor: str = "system") -> int:
        classification, _, _ = inv.resolve_classification()
        new_id = self._insert_returning_id(
            """INSERT INTO invoices(invoice_number, direction, doc_type, invoice_date,
               counterparty_name, counterparty_vat_number, net_amount, vat_amount,
               total_amount, tax_code, classification, currency, fatoora_uuid)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (inv.invoice_number, inv.direction.value, inv.doc_type.value,
             self._date_param(inv.invoice_date), inv.counterparty_name,
             inv.counterparty_vat_number,
             self._amount_param(inv.net_amount), self._amount_param(inv.vat_amount),
             self._amount_param(inv.total_amount),
             inv.tax_code, classification.value, inv.currency, inv.fatoora_uuid))
        self._conn.commit()
        self.log_audit("invoice_saved", "invoice", new_id, actor, inv.invoice_number)
        return new_id

    def get_invoice(self, invoice_id: int) -> Invoice:
        r = self._fetchone_dict(self._execute(
            "SELECT * FROM invoices WHERE id=?", (invoice_id,)))
        if r is None:
            raise KeyError(f"invoice id {invoice_id} not found")
        return Invoice(
            invoice_number=r["invoice_number"], direction=Direction(r["direction"]),
            doc_type=DocType(r["doc_type"]), invoice_date=_as_date(r["invoice_date"]),
            counterparty_name=r["counterparty_name"],
            counterparty_vat_number=r["counterparty_vat_number"],
            net_amount=_as_decimal(r["net_amount"]), vat_amount=_as_decimal(r["vat_amount"]),
            total_amount=_as_decimal(r["total_amount"]), tax_code=r["tax_code"],
            classification=Classification(r["classification"]),
            currency=r["currency"], fatoora_uuid=r["fatoora_uuid"])

    def list_invoices(self, period_start: date | None = None, period_end: date | None = None) -> list[Invoice]:
        sql, params = "SELECT id FROM invoices", []
        if period_start and period_end:
            sql += " WHERE invoice_date BETWEEN ? AND ?"
            params = [self._date_param(period_start), self._date_param(period_end)]
        sql += " ORDER BY invoice_date, id"
        return [self.get_invoice(int(r["id"]))
                for r in self._fetchall_dicts(self._execute(sql, params))]

    def count_invoices(self) -> int:
        row = self._fetchone_dict(self._execute("SELECT COUNT(*) AS c FROM invoices"))
        return int(row["c"])

    # -- tax returns ----------------------------------------------------------
    def save_tax_return(self, calc: TaxCalculation, status: str = "draft",
                        actor: str = "system") -> int:
        rid = self._insert_returning_id(
            """INSERT INTO tax_returns(period_start, period_end, status, output_vat,
               deductible_input_vat, net_vat_due) VALUES (?,?,?,?,?,?)""",
            (self._date_param(calc.period_start), self._date_param(calc.period_end), status,
             self._amount_param(calc.output_vat), self._amount_param(calc.deductible_input_vat),
             self._amount_param(calc.net_vat_due)))
        lines = [
            ("sales_taxable", calc.sales_net_taxable, calc.sales_vat_taxable),
            ("sales_zero_rated", calc.sales_net_zero_rated, calc.sales_vat_zero_rated),
            ("sales_exempt", calc.sales_net_exempt, Decimal("0")),
            ("purchases_deductible", calc.purchases_net_deductible, calc.purchases_vat_deductible),
            ("purchases_non_deductible", calc.purchases_net_non_deductible, calc.purchases_vat_non_deductible),
        ]
        self._executemany(
            "INSERT INTO tax_return_lines(tax_return_id, line_code, net_amount, vat_amount) VALUES (?,?,?,?)",
            [(rid, code, self._amount_param(net), self._amount_param(vat)) for code, net, vat in lines])
        for f in calc.findings:
            self.record_finding(f, tax_return_id=rid, commit=False)
        self._conn.commit()
        self.log_audit("tax_return_saved", "tax_return", rid, actor,
                       f"net_vat_due={calc.net_vat_due} status={status}")
        return rid

    def get_tax_return(self, tax_return_id: int) -> dict:
        r = self._fetchone_dict(self._execute(
            "SELECT * FROM tax_returns WHERE id=?", (tax_return_id,)))
        if r is None:
            raise KeyError(f"tax_return id {tax_return_id} not found")
        lines = self._fetchall_dicts(self._execute(
            "SELECT line_code, net_amount, vat_amount FROM tax_return_lines WHERE tax_return_id=? ORDER BY id",
            (tax_return_id,)))
        return {**r, "lines": lines}

    def record_review(self, tax_return_id: int, actor: str, action: str, comment: str = "") -> None:
        self._execute(
            "INSERT INTO reviews(tax_return_id, actor, action, comment) VALUES (?,?,?,?)",
            (tax_return_id, actor, action, comment))
        self._conn.commit()
        self.log_audit(f"review_{action}", "tax_return", tax_return_id, actor, comment)

    # -- findings -------------------------------------------------------------
    def record_finding(self, finding: Finding, tax_return_id: int | None = None, commit: bool = True) -> None:
        self._execute(
            "INSERT INTO risk_findings(tax_return_id, code, severity, message, invoice_number) VALUES (?,?,?,?,?)",
            (tax_return_id, finding.code, finding.severity.value, finding.message, finding.invoice_number))
        if commit:
            self._conn.commit()

    def list_findings(self, tax_return_id: int | None = None) -> list[dict]:
        if tax_return_id is None:
            return self._fetchall_dicts(self._execute("SELECT * FROM risk_findings ORDER BY id"))
        return self._fetchall_dicts(self._execute(
            "SELECT * FROM risk_findings WHERE tax_return_id=? ORDER BY id", (tax_return_id,)))

    # -- bank reconciliation ----------------------------------------------------
    def add_bank_transaction(self, txn: BankTransaction) -> int:
        new_id = self._insert_returning_id(
            "INSERT INTO bank_transactions(txn_date, description, amount, reference, balance_after) VALUES (?,?,?,?,?)",
            (self._date_param(txn.txn_date), txn.description, self._amount_param(txn.amount),
             txn.reference,
             self._amount_param(txn.balance_after) if txn.balance_after is not None else None))
        self._conn.commit()
        return new_id

    def find_bank_candidates(self, inv: Invoice, days: int = 30,
                             amount_tolerance: Decimal = Decimal("0.01")) -> list[dict]:
        expected = inv.signed_total if inv.direction is Direction.SALES else -inv.signed_total
        start = inv.invoice_date - timedelta(days=days)
        end = inv.invoice_date + timedelta(days=days)
        rows = self._fetchall_dicts(self._execute(
            "SELECT * FROM bank_transactions WHERE txn_date BETWEEN ? AND ?",
            (self._date_param(start), self._date_param(end))))
        return [{**r, "expected_amount": str(expected)}
                for r in rows if abs(_as_decimal(r["amount"]) - expected) <= amount_tolerance]

    def match_invoice_to_bank(self, invoice_id: int, bank_transaction_id: int,
                              matched_by: str, note: str = "") -> None:
        self._execute(
            "INSERT INTO invoice_bank_matches(invoice_id, bank_transaction_id, matched_by, note) VALUES (?,?,?,?)",
            (invoice_id, bank_transaction_id, matched_by, note))
        self._conn.commit()
        self.log_audit("bank_match", "invoice", invoice_id, matched_by,
                       f"bank_transaction_id={bank_transaction_id} {note}")
