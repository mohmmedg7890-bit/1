"""Behavioral tests for backend core plumbing: tenant context, TenantRepository,
UnitOfWork transactions/savepoints, pagination, idempotency, state machine,
outbox dispatch, domain events and health checks (all at/near 0% before E2).
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import unittest
from dataclasses import dataclass
from unittest import mock

from app.core.database import TenantRepository, apply_tenant_rls, connect_postgres, connect_sqlite
from app.core.errors import ConflictError, InvalidTransitionError, NotFoundError, PermissionDeniedError
from app.core.events import DomainEvent, EventBus
from app.core.health import check_health, database_check, health_payload
from app.core.idempotency import IdempotencyStore, payload_hash
from app.core.outbox import Outbox
from app.core.pagination import PageRequest, paginate, parse_page_query
from app.core.state_machine import StateMachine
from app.core.tenant_context import (
    TenantContext,
    assert_same_tenant,
    get_tenant_context,
    require_tenant_context,
    reset_tenant_context,
    run_with_tenant,
    set_tenant_context,
)
from app.core.unit_of_work import UnitOfWork


class TestTenantContext(unittest.TestCase):
    def test_tenant_defaults_to_company(self):
        self.assertEqual(TenantContext(company_id="acme").tenant_id, "acme")
        ctx = TenantContext(company_id="acme", tenant_id="est-1")
        self.assertEqual(ctx.tenant_id, "est-1")

    def test_company_required(self):
        with self.assertRaises(ValueError):
            TenantContext(company_id="")

    def test_has_role_and_admin_wildcard(self):
        ctx = TenantContext(company_id="a", roles=("accountant",))
        self.assertTrue(ctx.has_role("accountant"))
        self.assertFalse(ctx.has_role("owner"))
        admin = TenantContext(company_id="a", roles=("admin",))
        self.assertTrue(admin.has_role("owner"))  # admin implies every role

    def test_context_var_lifecycle_and_run_with_tenant(self):
        self.assertIsNone(get_tenant_context())
        with self.assertRaises(PermissionDeniedError):
            require_tenant_context()
        ctx = TenantContext(company_id="acme")
        result = run_with_tenant(ctx, lambda x: (get_tenant_context(), x), 41)
        self.assertIs(result[0], ctx)
        self.assertEqual(result[1], 41)
        self.assertIsNone(get_tenant_context())  # restored after run

    def test_set_reset_roundtrip(self):
        token = set_tenant_context(TenantContext(company_id="x"))
        try:
            self.assertEqual(require_tenant_context().tenant_id, "x")
        finally:
            reset_tenant_context(token)
        self.assertIsNone(get_tenant_context())

    def test_assert_same_tenant(self):
        ctx = TenantContext(company_id="acme")
        assert_same_tenant("acme", ctx)
        with self.assertRaises(PermissionDeniedError):
            assert_same_tenant("other", ctx)


@dataclass
class _Rec:
    id: str
    tenant_id: str
    label: str = ""


class TestTenantRepository(unittest.TestCase):
    def setUp(self):
        self.repo = TenantRepository("things")
        self._token = set_tenant_context(TenantContext(company_id="t1"))
        # reset whichever token is current at cleanup time (tests may switch tenant)
        self.addCleanup(lambda: reset_tenant_context(self._token))

    def test_crud_scoped_to_current_tenant(self):
        self.assertIsNone(self.repo.add(_Rec("r1", "t1", "one")).id or None) if False else None
        rec = self.repo.add(_Rec("r1", "t1", "one"))
        self.repo.add(_Rec("r2", "t1", "two"))
        self.assertIs(self.repo.get("r1"), rec)
        self.assertEqual(self.repo.count(), 2)
        self.assertEqual([r.id for r in self.repo.list()], ["r1", "r2"])
        self.repo.delete("r1")
        self.assertEqual(self.repo.count(), 1)
        with self.assertRaises(NotFoundError):
            self.repo.get("r1")

    def test_cross_tenant_add_and_read_are_denied(self):
        self.repo.add(_Rec("r1", "t1"))
        with self.assertRaises(PermissionError):
            self.repo.add(_Rec("r9", "t2"))
        reset_tenant_context(self._token)
        self._token = set_tenant_context(TenantContext(company_id="t2"))
        with self.assertRaises(NotFoundError):  # existence must not leak
            self.repo.get("r1")
        self.assertEqual(self.repo.list(), [])

    def test_record_without_id_rejected(self):
        with self.assertRaises(ValueError):
            self.repo.add({"tenant_id": "t1"})

    def test_dict_records_supported(self):
        self.repo.add({"id": "d1", "tenant_id": "t1", "v": 1})
        self.assertEqual(self.repo.get("d1")["v"], 1)


class TestDatabaseHelpers(unittest.TestCase):
    def test_connect_sqlite_enables_foreign_keys(self):
        conn = connect_sqlite()
        try:
            self.assertEqual(conn.execute("PRAGMA foreign_keys").fetchone()[0], 1)
        finally:
            conn.close()

    def test_connect_postgres_requires_dsn(self):
        with mock.patch.dict(os.environ, {"ABU_ALI_POSTGRES_DSN": ""}):
            with self.assertRaises(RuntimeError):
                connect_postgres()

    def test_apply_tenant_rls_noop_on_sqlite(self):
        conn = connect_sqlite()
        try:
            apply_tenant_rls(conn.cursor(), "t1")  # must not raise on sqlite
        finally:
            conn.close()

    def test_tenant_filter_sql_fragment(self):
        from app.core.database import tenant_filter_sql
        self.assertIn("app.tenant_id", tenant_filter_sql())


class TestUnitOfWork(unittest.TestCase):
    def setUp(self):
        self.conn = connect_sqlite()
        self.conn.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, label TEXT)")
        self.conn.commit()

    def tearDown(self):
        self.conn.close()

    def _labels(self):
        return [r[0] for r in self.conn.execute("SELECT label FROM items ORDER BY id")]

    def test_commit_on_success(self):
        with UnitOfWork(self.conn) as uow:
            uow.execute("INSERT INTO items (label) VALUES (?)", ("a",))
        self.assertEqual(self._labels(), ["a"])

    def test_rollback_on_exception(self):
        with self.assertRaises(RuntimeError):
            with UnitOfWork(self.conn) as uow:
                uow.execute("INSERT INTO items (label) VALUES (?)", ("lost",))
                raise RuntimeError("boom")
        self.assertEqual(self._labels(), [])

    def test_nested_savepoint_rolls_back_inner_only(self):
        with UnitOfWork(self.conn) as uow:
            uow.execute("INSERT INTO items (label) VALUES (?)", ("outer-1",))
            try:
                with UnitOfWork(self.conn) as inner:
                    inner.execute("INSERT INTO items (label) VALUES (?)", ("inner",))
                    raise RuntimeError("inner fails")
            except RuntimeError:
                pass
            uow.execute("INSERT INTO items (label) VALUES (?)", ("outer-2",))
        self.assertEqual(self._labels(), ["outer-1", "outer-2"])

    def test_nested_success_releases_savepoint(self):
        with UnitOfWork(self.conn):
            with UnitOfWork(self.conn) as inner:
                inner.execute("INSERT INTO items (label) VALUES (?)", ("inner-ok",))
        self.assertEqual(self._labels(), ["inner-ok"])

    def test_execute_falls_back_to_percent_s_placeholders(self):
        calls = []

        class FakeCursor:
            def execute(self, sql, params=()):
                calls.append(sql)
                if "?" in sql:
                    raise TypeError("qmark not supported")

        class FakeConn:
            def cursor(self):
                return FakeCursor()

            def commit(self):
                pass

            def rollback(self):
                pass

        UnitOfWork(FakeConn()).execute("INSERT INTO t VALUES (?)", (1,))
        self.assertEqual(calls[0], "INSERT INTO t VALUES (?)")
        self.assertEqual(calls[1], "INSERT INTO t VALUES (%s)")


class TestPagination(unittest.TestCase):
    def test_request_validation(self):
        with self.assertRaises(ValueError):
            PageRequest(page=0)
        with self.assertRaises(ValueError):
            PageRequest(page_size=0)
        with self.assertRaises(ValueError):
            PageRequest(page_size=201)

    def test_paginate_slices_and_counts_pages(self):
        seq = list(range(10))
        page2 = paginate(seq, PageRequest(page=2, page_size=3))
        self.assertEqual(page2.items, [3, 4, 5])
        self.assertEqual((page2.total, page2.pages), (10, 4))
        self.assertEqual(paginate([], PageRequest()).pages, 1)  # never zero pages
        beyond = paginate(seq, PageRequest(page=99, page_size=3))
        self.assertEqual(beyond.items, [])

    def test_sort_key_and_descending(self):
        page = paginate(["bb", "a", "ccc"], PageRequest(page_size=2, descending=True),
                        key=len)
        self.assertEqual(page.items, ["ccc", "bb"])

    def test_parse_page_query(self):
        req = parse_page_query({"page": "3", "page_size": "10", "desc": "true"})
        self.assertEqual((req.page, req.page_size, req.descending), (3, 10, True))
        self.assertFalse(parse_page_query({}).descending)
        self.assertEqual(paginate([1], PageRequest()).to_dict()["total"], 1)


class TestIdempotencyStore(unittest.TestCase):
    def test_same_key_same_payload_executes_once(self):
        store = IdempotencyStore()
        calls = {"n": 0}

        def fn():
            calls["n"] += 1
            return {"receipt": calls["n"]}

        first = store.execute_once("t1", "k1", {"a": 1, "b": 2}, fn)
        second = store.execute_once("t1", "k1", {"b": 2, "a": 1}, fn)  # order-insensitive
        self.assertEqual(calls["n"], 1)
        self.assertIs(first, second)

    def test_same_key_different_payload_conflicts(self):
        store = IdempotencyStore()
        store.execute_once("t1", "k1", {"a": 1}, lambda: "ok")
        with self.assertRaises(ConflictError):
            store.execute_once("t1", "k1", {"a": 2}, lambda: "other")

    def test_empty_key_and_tenant_separation(self):
        store = IdempotencyStore()
        with self.assertRaises(ValueError):
            store.execute_once("t1", "", {}, lambda: None)
        store.execute_once("t1", "k", {"a": 1}, lambda: "t1-result")
        self.assertEqual(store.execute_once("t2", "k", {"a": 9}, lambda: "t2-result"),
                         "t2-result")
        self.assertIsNotNone(store.get("t1", "k"))
        self.assertIsNone(store.get("t1", "missing"))

    def test_payload_hash_is_canonical(self):
        self.assertEqual(payload_hash({"b": 1, "a": 2}), payload_hash({"a": 2, "b": 1}))
        self.assertNotEqual(payload_hash({"a": 1}), payload_hash({"a": 2}))


class TestStateMachine(unittest.TestCase):
    def setUp(self):
        self.sm = StateMachine({"draft": {"posted"}, "posted": {"closed"},
                                "closed": set()}, initial="draft")

    def test_allowed_and_can(self):
        self.assertEqual(self.sm.allowed("draft"), {"posted"})
        self.assertEqual(self.sm.allowed("unknown-state"), set())
        self.assertTrue(self.sm.can("draft", "posted"))
        self.assertFalse(self.sm.can("draft", "closed"))

    def test_assert_and_move(self):
        @dataclass
        class Doc:
            status: str = "draft"

        doc = Doc()
        self.assertEqual(self.sm.move(doc, "posted"), "posted")
        self.assertEqual(doc.status, "posted")
        with self.assertRaises(InvalidTransitionError):
            self.sm.move(doc, "draft")
        with self.assertRaises(InvalidTransitionError):
            self.sm.assert_can("closed", "posted")


class TestOutboxAndEvents(unittest.TestCase):
    def test_event_to_dict_and_bus_dispatch(self):
        bus = EventBus()
        seen = []
        bus.subscribe("invoice.issued", seen.append)
        bus.subscribe("other", lambda e: seen.append("wrong"))
        event = DomainEvent(event_type="invoice.issued", tenant_id="t1",
                            entity_type="invoice", entity_id="i1", payload={"x": 1})
        d = event.to_dict()
        self.assertEqual(d["entity_id"], "i1")
        self.assertEqual(d["payload"], {"x": 1})
        self.assertIn("T", d["occurred_at"])  # ISO timestamp
        bus.publish(event)
        self.assertEqual(seen, [event])
        self.assertEqual(bus.published, [event])

    def test_outbox_dispatch_success_failure_and_cap(self):
        outbox = Outbox()
        e1 = DomainEvent(event_type="a", tenant_id="t1")
        e2 = DomainEvent(event_type="b", tenant_id="t1")
        outbox.enqueue(e1)
        outbox.enqueue(e2)
        self.assertEqual(len(outbox.pending_messages()), 2)

        sent = []
        result = outbox.dispatch_pending(sent.append)
        self.assertEqual(result, {"sent": 2, "failed": 0, "pending": 0})
        self.assertEqual(sent, [e1, e2])

        def boom(event):
            raise RuntimeError("downstream down")

        outbox.enqueue(DomainEvent(event_type="c", tenant_id="t1"))
        res2 = outbox.dispatch_pending(boom)
        self.assertEqual(res2["failed"], 1)
        msg = outbox.pending_messages()[0]
        self.assertEqual((msg.attempts, msg.last_error), (1, "downstream down"))
        # at max_attempts the message is skipped, not retried forever
        msg.attempts = 5
        res3 = outbox.dispatch_pending(boom)
        self.assertEqual(res3, {"sent": 0, "failed": 0, "pending": 1})
        self.assertEqual(msg.attempts, 5)


class TestHealthChecks(unittest.TestCase):
    def test_check_health_ok_degraded_and_never_raises(self):
        ok = check_health({"db": lambda: True})
        self.assertEqual(ok["status"], "ok")
        self.assertTrue(ok["checks"]["db"]["ok"])
        degraded = check_health({"db": lambda: False,
                                 "explode": lambda: (_ for _ in ()).throw(ValueError("x"))})
        self.assertEqual(degraded["status"], "degraded")
        self.assertFalse(degraded["checks"]["explode"]["ok"])
        self.assertEqual(check_health()["status"], "ok")
        self.assertEqual(check_health(None)["checks"], {})

    def test_database_check_and_payload(self):
        conn = connect_sqlite()
        try:
            self.assertTrue(database_check(conn))
            payload = health_payload(conn)
            self.assertTrue(payload["checks"]["database"]["ok"])
            self.assertEqual(health_payload()["checks"], {})
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()
