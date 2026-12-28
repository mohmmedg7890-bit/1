"""Database access: PostgreSQL connections, atomic transactions, tenant RLS.

Production persistence is PostgreSQL (DB-API connection from
``ABU_ALI_POSTGRES_DSN`` via psycopg). UnitOfWork also works over SQLite
connections so the domain layer is testable offline. Tenant isolation has
two layers: (1) this module's TenantRepository checks the tenant context on
every access; (2) ``apply_tenant_rls`` sets ``app.tenant_id`` so PostgreSQL
row-level security policies (migration 002) can enforce it in the database.
"""
from __future__ import annotations
import os
import sqlite3

from .tenant_context import assert_same_tenant, get_tenant_context, require_tenant_context


def connect_postgres(dsn: str | None = None):
    """Lazily import psycopg/psycopg2 and connect. Never called at import time."""
    import importlib
    dsn = (dsn or os.environ.get("ABU_ALI_POSTGRES_DSN", "")).strip()
    if not dsn:
        raise RuntimeError("ABU_ALI_POSTGRES_DSN is not set")
    last = None
    for name in ("psycopg", "psycopg2"):
        try:
            module = importlib.import_module(name)
            return module.connect(dsn)
        except ImportError as exc:
            last = exc
    raise ImportError("Install a PostgreSQL driver: pip install 'psycopg[binary]'") from last


def connect_sqlite(path: str = ":memory:"):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def apply_tenant_rls(cursor, tenant_id: str) -> None:
    """Set the transaction-local tenant for PostgreSQL RLS policies.
    No-op for sqlite (isolation enforced by TenantRepository)."""
    try:
        cursor.execute("SELECT set_config('app.tenant_id', %s, true)", (str(tenant_id),))
    except Exception:
        try:
            cursor.execute("SELECT set_config('app.tenant_id', ?, true)", (str(tenant_id),))
        except Exception:
            pass


def tenant_filter_sql(base: str = "tenant_id") -> str:
    """SQL fragment helpers must use parameterised values at call sites;
    this returns only the column expression for RLS-aware queries."""
    return f"{base} = current_setting('app.tenant_id', true)"


class TenantRepository:
    """In-memory tenant-scoped repository over dataclass/dict records.

    This is the test/dev stand-in behind the same interface the
    PostgreSQL repositories use: every read/write asserts the record's
    tenant matches the current TenantContext, and cross-tenant reads
    behave as NotFound (existence is not leaked)."""

    def __init__(self, name: str = "records"):
        self.name = name
        self._data: dict[str, object] = {}

    @staticmethod
    def _tenant_of(record):
        return getattr(record, "tenant_id", None) or (
            record.get("tenant_id") if isinstance(record, dict) else None)

    @staticmethod
    def _id_of(record):
        return getattr(record, "id", None) or (record.get("id") if isinstance(record, dict) else None)

    def add(self, record):
        ctx = require_tenant_context()
        tenant = self._tenant_of(record)
        if tenant is not None and str(tenant) != str(ctx.tenant_id):
            raise PermissionError("Record tenant does not match context tenant")
        rid = self._id_of(record)
        if rid is None:
            raise ValueError("Record needs an id before add()")
        self._data[(str(ctx.tenant_id), str(rid))] = record
        return record

    def get(self, record_id: str):
        ctx = require_tenant_context()
        record = self._data.get((str(ctx.tenant_id), str(record_id)))
        if record is None:
            from .errors import NotFoundError
            raise NotFoundError(f"{self.name} record not found: {record_id}")
        return record

    def list(self, predicate=None) -> list:
        ctx = require_tenant_context()
        out = [r for (t, _), r in self._data.items() if t == str(ctx.tenant_id)]
        return [r for r in out if predicate is None or predicate(r)]

    def delete(self, record_id: str) -> None:
        record = self.get(record_id)  # asserts tenant + existence
        ctx = require_tenant_context()
        del self._data[(str(ctx.tenant_id), str(record_id))]
        _ = record

    def count(self) -> int:
        return len(self.list())
