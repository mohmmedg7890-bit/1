"""Live Chromium smoke tests (real browser, local test server).

Skipped unless a Chromium executable is available via
ABU_ALI_CHROMIUM_PATH (or on PATH) AND Playwright is installed:

    pip install playwright
    ABU_ALI_CHROMIUM_PATH=/path/to/chromium python -m unittest \\
        desktop.abu_ali_browser.tests.test_live_chromium

This exercises the same paths as the offline suite but against a real
DOM: navigation policy, snapshots, screenshots, analysis, extraction,
tabs, and the full preview -> grant -> ticket -> gate -> execute flow
for a state-changing fill that must land in the live page.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))

import base64
import http.client
import json
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

from desktop.abu_ali_browser.audit_logs.store import AuditLog
from desktop.abu_ali_browser.automation_engine.executor import ExecutionRefused, execute
from desktop.abu_ali_browser.automation_engine.plans import ActionPlan
from desktop.abu_ali_browser.automation_engine.preview import build_preview
from desktop.abu_ali_browser.browser_core.engine import PlaywrightEngine, detect_chromium
from desktop.abu_ali_browser.browser_core.profiles import ProfileManager
from desktop.abu_ali_browser.data_extraction.extractors import extract_links, extract_tables
from desktop.abu_ali_browser.desktop_app.bridge import make_server
from desktop.abu_ali_browser.desktop_app.config import AppConfig
from desktop.abu_ali_browser.execution_mode.gate import ExecutionGate
from desktop.abu_ali_browser.page_analyzer.analyzer import analyze_html, sensitive_fields
from desktop.abu_ali_browser.page_analyzer.dom import read_snapshot
from desktop.abu_ali_browser.permissions.engine import PermissionEngine
from desktop.abu_ali_browser.permissions.kill_switch import KillSwitch
from desktop.abu_ali_browser.permissions.models import ALLOW, DENY
from desktop.abu_ali_browser.permissions.tickets import TicketStore
from desktop.abu_ali_browser.security.policy import NavigationPolicy
from desktop.abu_ali_browser.tabs_manager.registry import TabRegistry

REPORT_HTML = """<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<title>تقرير المبيعات اليومي</title></head><body>
<h1>تقرير المبيعات</h1>
<table><thead><tr><th>المرجع</th><th>المبلغ</th></tr></thead>
<tbody><tr><td>INV-2001</td><td>12500</td></tr><tr><td>INV-2002</td><td>9300</td></tr></tbody></table>
<a href="/login">صفحة الدخول</a>
<form id="noteForm"><label>ملاحظة<input id="note" name="note" type="text"></label>
<button id="saveBtn" type="button">حفظ</button></form>
</body></html>"""

LOGIN_HTML = """<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<title>دخول المنصة</title></head><body><h1>تسجيل الدخول</h1>
<form><label>المستخدم<input name="username" type="text"></label>
<label>كلمة المرور<input name="password" type="password" required></label>
<button type="submit">دخول</button></form></body></html>"""

PAGES = {"/report": REPORT_HTML, "/login": LOGIN_HTML}


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = PAGES.get(self.path)
        if body is None:
            self.send_response(404)
            self.end_headers()
            return
        data = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


def _playwright_importable() -> bool:
    try:
        import playwright  # noqa: F401
        return True
    except ImportError:
        return False


_LIVE_OK = bool(detect_chromium()) and _playwright_importable()


@unittest.skipUnless(
    _LIVE_OK,
    "live Chromium unavailable: install playwright and set ABU_ALI_CHROMIUM_PATH (or put chromium on PATH)",
)
class TestLiveChromium(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._env_patch = mock.patch.dict(os.environ, {"ABU_ALI_BROWSER_ALLOWED_HOSTS": "127.0.0.1"})
        cls._env_patch.start()
        cls._server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        cls.base = f"http://127.0.0.1:{cls._server.server_address[1]}"
        threading.Thread(target=cls._server.serve_forever, daemon=True).start()
        cls._tmp = tempfile.mkdtemp(prefix="abu-live-test-")
        cls.policy = NavigationPolicy()
        cls.engine = PlaywrightEngine(
            headless=True,
            profile_name="live-test",
            profiles=ProfileManager(os.path.join(cls._tmp, "profiles")),
        )

    @classmethod
    def tearDownClass(cls):
        try:
            cls.engine.close()
        finally:
            cls._server.shutdown()
            cls._env_patch.stop()

    def test_policy_local_and_blocked(self):
        self.assertTrue(self.policy.allows(self.base + "/report"))
        self.assertFalse(self.policy.allows("https://evil.example.com/x"))
        self.assertFalse(self.policy.allows("file:///etc/passwd"))

    def test_live_snapshot(self):
        snap = self.engine.get(self.base + "/report")
        self.assertIn("تقرير", snap.title)
        self.assertIn("<table", snap.html)
        self.assertIn("INV-2001", snap.text)

    def test_live_screenshot_png(self):
        png = self.engine.screenshot_bytes(self.base + "/report")
        self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
        self.assertGreater(len(png), 1000)

    def test_analyzer_content_vs_login(self):
        report = self.engine.get(self.base + "/report")
        self.assertEqual(analyze_html(report.html, report.url).kind, "content")
        login = self.engine.get(self.base + "/login")
        self.assertEqual(analyze_html(login.html, login.url).kind, "login")
        self.assertIn("password", sensitive_fields(read_snapshot(login.html)))

    def test_extract_table_and_links_live(self):
        snap = self.engine.get(self.base + "/report")
        tables = extract_tables(snap.html)
        self.assertTrue(tables)
        self.assertTrue(any("INV-2001" in c for row in tables[0] for c in row))
        links = extract_links(snap.html, base_url=snap.url)
        self.assertTrue(any(link["href"].startswith(self.base) for link in links))

    def test_tabs_live_open(self):
        reg = TabRegistry()
        t1 = reg.create(url=self.base + "/report")
        t2 = reg.create(url=self.base + "/login")
        snap = self.engine.open_tab(t2.id, self.base + "/login")
        self.assertIn("/login", snap.url)
        reg.activate(t1.id)
        self.assertEqual(reg.active_tab_id, t1.id)
        self.assertEqual(reg.close(t2.id).status, "closed")

    def test_gate_fill_lands_in_dom(self):
        perm = PermissionEngine(self.policy)
        perm.grant("fill", "127.0.0.1", "tester")
        gate = ExecutionGate(perm, KillSwitch(), TicketStore())
        self.engine.get(self.base + "/report")
        plan = ActionPlan(kind="fill", target_url=self.base + "/report",
                          selector="#note", value="live-ok")
        preview = build_preview(plan, policy=self.policy)
        self.assertTrue(preview.allowed, preview.risks)
        ticket = gate.tickets.issue(plan.plan_hash(), "tester")
        self.assertEqual(gate.authorize(plan, preview, ticket_id=ticket.id).decision, ALLOW)
        result = execute(plan, self.engine, confirmed=True, ticket_authorized=True)
        self.assertTrue(result["executed"])
        self.assertEqual(self.engine._page.input_value("#note"), "live-ok")

    def test_ticket_single_use_and_executor_refusal(self):
        perm = PermissionEngine(self.policy)
        perm.grant("fill", "127.0.0.1", "tester")
        gate = ExecutionGate(perm, KillSwitch(), TicketStore())
        plan = ActionPlan(kind="fill", target_url=self.base + "/report",
                          selector="#note", value="x")
        preview = build_preview(plan, policy=self.policy)
        ticket = gate.tickets.issue(plan.plan_hash(), "tester")
        self.assertEqual(gate.authorize(plan, preview, ticket_id=ticket.id).decision, ALLOW)
        self.assertNotEqual(gate.authorize(plan, preview, ticket_id=ticket.id).decision, ALLOW)
        with self.assertRaises(ExecutionRefused):
            execute(plan, self.engine, confirmed=True, ticket_authorized=False)

    def test_kill_switch_denies(self):
        gate = ExecutionGate(PermissionEngine(self.policy), KillSwitch(), TicketStore())
        gate.kill_switch.trip("global")
        plan = ActionPlan(kind="navigate", target_url=self.base + "/report")
        result = gate.authorize(plan, build_preview(plan, policy=self.policy))
        self.assertEqual(result.decision, DENY)

    def test_bridge_navigate_live_end_to_end(self):
        config = AppConfig(
            profiles=ProfileManager(root=os.path.join(self._tmp, "bridge-profiles")),
            policy=NavigationPolicy(allowed_hosts={"127.0.0.1"}),
            bridge_host="127.0.0.1", bridge_port=0)
        server = make_server(config, token="live-bridge-token", port=0)
        port = server.server_address[1]
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            def call(payload, token="live-bridge-token"):
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=120)
                headers = {"Content-Type": "application/json", "X-Browser-Token": token}
                conn.request("POST", "/navigate-live", body=json.dumps(payload), headers=headers)
                resp = conn.getresponse()
                body = json.loads(resp.read().decode("utf-8"))
                conn.close()
                return resp.status, body

            status, body = call({"url": self.base + "/report"})
            self.assertEqual(status, 200, body)
            self.assertTrue(body["live"])
            self.assertEqual(body["kind"], "content")
            self.assertIn("تقرير", body["title"])

            status, body = call({"url": self.base + "/login"})
            self.assertEqual(status, 200, body)
            self.assertEqual(body["kind"], "login")

            status, body = call({"url": "https://evil.example.com/x"})
            self.assertEqual(status, 403, body)

            status, body = call({"url": self.base + "/report"}, token="wrong")
            self.assertEqual(status, 401, body)

            status, body = call({"url": self.base + "/report", "screenshot": True})
            self.assertEqual(status, 200, body)
            png = base64.b64decode(body["screenshot_png_b64"])
            self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")

            audit = AuditLog(str(config.profiles.audit_path()))
            ok, bad_at = audit.verify_chain()
            self.assertTrue(ok, f"audit chain broken at {bad_at}")
            self.assertTrue(any(e.get("action") == "navigate_live" for e in audit.query()))
        finally:
            server.bridge_state.close()
            server.shutdown()
            server.server_close()

    def test_audit_chain_after_execution(self):
        audit = AuditLog(os.path.join(self._tmp, "audit-live.jsonl"))
        self.engine.get(self.base + "/report")
        plan = ActionPlan(kind="navigate", target_url=self.base + "/report")
        execute(plan, self.engine, audit=audit, actor="live-test")
        ok, bad_at = audit.verify_chain()
        self.assertTrue(ok, f"chain broken at {bad_at}")
        self.assertGreaterEqual(len(audit.query()), 1)


if __name__ == "__main__":
    unittest.main()
