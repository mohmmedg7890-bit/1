"""Unit of work: one atomic transaction boundary with nested savepoints."""
from __future__ import annotations

import threading

from .database import apply_tenant_rls
from .tenant_context import get_tenant_context


class UnitOfWork:
    """Context manager over a DB-API connection.

    Usage:
        with UnitOfWork(conn) as uow:
            uow.execute("INSERT ...", params)
    Commits on success, rolls back on exception. Nested use creates
    savepoints so an inner failure can roll back without losing the outer
    transaction (PostgreSQL/SQLite both support SAVEPOINT).

    Nesting is tracked per connection, so the natural pattern of wrapping
    an inner ``UnitOfWork(conn)`` inside an outer one on the same
    connection creates a savepoint instead of a second, independent
    transaction boundary (which would roll back the outer work).
    """

    # id(connection) -> {"depth": int, "savepoints": [str]}; entries exist
    # only while a unit of work is open on that connection.
    _states: dict[int, dict] = {}
    _states_lock = threading.Lock()

    def __init__(self, connection):
        self.connection = connection

    def _state(self, create: bool = True):
        key = id(self.connection)
        with UnitOfWork._states_lock:
            state = UnitOfWork._states.get(key)
            if state is None and create:
                state = {"depth": 0, "savepoints": []}
                UnitOfWork._states[key] = state
            return state

    @property
    def _depth(self) -> int:
        state = self._state(create=False)
        return state["depth"] if state else 0

    @property
    def _savepoints(self) -> list:
        state = self._state(create=False)
        return state["savepoints"] if state else []

    def __enter__(self):
        state = self._state()
        if state["depth"] == 0:
            ctx = get_tenant_context()
            if ctx is not None:
                apply_tenant_rls(self.connection.cursor(), ctx.tenant_id)
        else:
            name = f"uow_sp_{state['depth']}"
            self.connection.cursor().execute(f"SAVEPOINT {name}")
            state["savepoints"].append(name)
        state["depth"] += 1
        return self

    def __exit__(self, exc_type, exc, tb):
        state = self._state(create=False)
        if state is None:
            return False
        state["depth"] -= 1
        if state["depth"] == 0:
            UnitOfWork._states.pop(id(self.connection), None)
            if exc_type is None:
                self.connection.commit()
            else:
                self.connection.rollback()
        else:
            name = state["savepoints"].pop()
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
