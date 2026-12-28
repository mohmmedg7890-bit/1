"""Unit of work: one atomic transaction boundary with nested savepoints."""
from __future__ import annotations

from .database import apply_tenant_rls
from .tenant_context import get_tenant_context


class UnitOfWork:
    """Context manager over a DB-API connection.

    Usage:
        with UnitOfWork(conn) as uow:
            uow.execute("INSERT ...", params)
    Commits on success, rolls back on exception. Nested use creates
    savepoints so an inner failure can roll back without losing the outer
    transaction (PostgreSQL/SQLite both support SAVEPOINT)."""

    def __init__(self, connection):
        self.connection = connection
        self._depth = 0
        self._savepoints: list[str] = []

    def __enter__(self):
        if self._depth == 0:
            ctx = get_tenant_context()
            if ctx is not None:
                apply_tenant_rls(self.connection.cursor(), ctx.tenant_id)
        else:
            name = f"uow_sp_{self._depth}"
            self.connection.cursor().execute(f"SAVEPOINT {name}")
            self._savepoints.append(name)
        self._depth += 1
        return self

    def __exit__(self, exc_type, exc, tb):
        self._depth -= 1
        if self._depth == 0:
            if exc_type is None:
                self.connection.commit()
            else:
                self.connection.rollback()
        else:
            name = self._savepoints.pop()
            cursor = self.connection.cursor()
            if exc_type is None:
                cursor.execute(f"RELEASE SAVEPOINT {name}")
            else:
                cursor.execute(f"ROLLBACK TO SAVEPOINT {name}")
                cursor.execute(f"RELEASE SAVEPOINT {name}")
        return False

    def execute(self, sql: str, params=()):
        cursor = self.connection.cursor()
        # sqlite uses '?', psycopg uses '%s' — translate only when needed.
        if "%s" not in sql and "?" in sql:
            try:
                cursor.execute(sql, params)
                return cursor
            except Exception:
                cursor.execute(sql.replace("?", "%s"), params)
                return cursor
        cursor.execute(sql, params)
        return cursor
