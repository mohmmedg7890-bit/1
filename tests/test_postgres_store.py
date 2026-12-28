"""PostgreSQL dialect tests.

Offline: a fake DB-API connection verifies placeholder translation,
RETURNING-id handling, DATE/NUMERIC normalization and schema execution.
Live: set ABU_ALI_TEST_POSTGRES_DSN to a *disposable* database to run a
real round-trip (skipped otherwise — never against production data).
"""

import os
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path
from unittest import mock

from abu_ali_tax.models import Direction, Invoice
from abu_ali_tax.store import TaxStore

ROOT = Path(__file__).resolve().parents[1]


class FakeCursor:
    def __init__(self, conn):
        self.conn = conn
        self.description = None
        self._rows = []
        self.lastrowid = None

    def execute(self, sql, params=None):
        self.conn.recorded.append((sql, params))
        if self.conn.responses:
            columns, rows = self.conn.responses.pop(0)
            self.description = [(c,) for c in columns]
            self._rows = list(rows)

    def executemany(self, sql, seq):
        self.conn.recorded.append((sql, list(seq)))

    def fetchone(self):
        return self._rows.pop(0) if self._rows else None

    def fetchall(self):
        rows, self._rows = self._rows, []
        return rows


class FakeConnection:
    def __init__(self):
        self.recorded = []
        self.responses = []
        self.commits = 0
        self.closed = False

    def cursor(self):
        return FakeCursor(self)

    def commit(self):
        self.commits += 1

    def close(self):
        self.closed = True


def sample_invoice():
    return Invoice(invoice_number="INV-PG-1", direction=Direction.SALES,
                   invoice_date=date(2026, 10, 5), counterparty_name="عميل",
                   counterparty_vat_number="310055501200003",
                   net_amount=Decimal("100000"), vat_amount=Decimal("15000"),
                   tax_code="STD15")


class TestPostgresDialectOffline(unittest.TestCase):
    def test_init_executes_postgres_schema(self):
        conn = FakeConnection()
        TaxStore.postgres(conn)
        sqls = [sql for sql, _ in conn.recorded]
        joined = "\n".join(sqls)
        self.assertIn("GENERATED ALWAYS AS IDENTITY", joined)
        self.assertIn("NUMERIC(15,2)", joined)
        self.assertIn("TIMESTAMPTZ", joined)
        self.assertNotIn("datetime('now')", joined)
        self.assertGreaterEqual(conn.commits, 1)

    def test_save_invoice_translates_placeholders_and_uses_returning(self):
        conn = FakeConnection()
        store = TaxStore.postgres(conn)
        conn.recorded.clear()
        conn.responses.append((["id"], [(42,)]))  # RETURNING id fetch
        new_id = store.save_invoice(sample_invoice())
        self.assertEqual(new_id, 42)
        insert_sql, params = conn.recorded[0]
        self.assertIn("%s", insert_sql)
        self.assertNotIn("?", insert_sql)
        self.assertIn("RETURNING id", insert_sql)
        # DATE stays a date object and money stays Decimal for PG drivers
        self.assertEqual(params[3], date(2026, 10, 5))
        self.assertEqual(params[6], Decimal("100000.00"))
        # externally-owned connection must NOT be closed by the store
        store.close()
        self.assertFalse(conn.closed)

    def test_get_invoice_normalizes_date_and_decimal(self):
        conn = FakeConnection()
        store = TaxStore.postgres(conn)
        columns = ["invoice_number", "direction", "doc_type", "invoice_date",
                   "counterparty_name", "counterparty_vat_number", "net_amount",
                   "vat_amount", "total_amount", "tax_code", "classification",
                   "currency", "fatoora_uuid"]
        row = ("INV-PG-1", "sales", "invoice", date(2026, 10, 5), "عميل",
               "310055501200003", Decimal("100000.00"), Decimal("15000.00"),
               Decimal("115000.00"), "STD15", "taxable", "SAR", None)
        conn.responses.append((columns, [row]))
        got = store.get_invoice(42)
        self.assertEqual(got.invoice_date, date(2026, 10, 5))
        self.assertEqual(got.net_amount, Decimal("100000.00"))
        self.assertEqual(got.total_amount, Decimal("115000.00"))

    def test_postgres_dsn_without_driver_is_actionable(self):
        # The store accepts psycopg OR psycopg2; the no-driver error path
        # only applies when neither is importable in this environment.
        import importlib.util
        if importlib.util.find_spec("psycopg") or importlib.util.find_spec("psycopg2"):
            self.skipTest("a PostgreSQL driver is installed in this environment")
        with self.assertRaises(ImportError) as ctx:
            TaxStore.postgres_dsn("postgresql://u:p@localhost/db")
        self.assertIn("pip install", str(ctx.exception))


class TestPostgresSchemaFile(unittest.TestCase):
    def test_production_schema_contents(self):
        text = (ROOT / "db" / "schema.postgres.sql").read_text(encoding="utf-8")
        self.assertIn("GENERATED ALWAYS AS IDENTITY", text)
        self.assertIn("NUMERIC(15, 2)", text)
        self.assertIn("prevent_audit_mutation", text)          # append-only audit
        self.assertIn("CHECK (filing_channel IN ('manual_portal', 'manual_mobile_app'))", text)
        self.assertIn("fatoora_uuid", text)
        self.assertNotIn("datetime('now')", text)


@unittest.skipUnless(os.environ.get("ABU_ALI_TEST_POSTGRES_DSN"),
                     "set ABU_ALI_TEST_POSTGRES_DSN (disposable DB) to run the live round-trip")
class TestPostgresLive(unittest.TestCase):
    def test_round_trip(self):
        with TaxStore.postgres_dsn(os.environ["ABU_ALI_TEST_POSTGRES_DSN"]) as store:
            # Baseline-relative: a reused disposable DB may already hold rows
            # from earlier runs; assert the delta, not an assumed empty DB.
            before = store.count_invoices()
            new_id = store.save_invoice(sample_invoice())
            got = store.get_invoice(new_id)
            self.assertEqual(got.invoice_number, "INV-PG-1")
            self.assertEqual(got.net_amount, Decimal("100000.00"))
            self.assertEqual(store.count_invoices(), before + 1)


if __name__ == "__main__":
    unittest.main()
