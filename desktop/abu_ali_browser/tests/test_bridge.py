import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))

import http.client
import json
import tempfile
import threading
import unittest

from desktop.abu_ali_browser.browser_core.profiles import ProfileManager
from desktop.abu_ali_browser.desktop_app.bridge import make_server
from desktop.abu_ali_browser.desktop_app.config import AppConfig
from desktop.abu_ali_browser.security.policy import NavigationPolicy

CONTENT = "<html><head><title>أهلاً</title></head><body><p>محتوى</p></body></html>"


class TestBridge(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        config = AppConfig(profiles=ProfileManager(root=self.tmp.name),
                           policy=NavigationPolicy(), bridge_host="127.0.0.1", bridge_port=0)
        self.server = make_server(config, token="test-token", port=0)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def _req(self, method, path, payload=None, token=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        headers = {"Content-Type": "application/json"}
        if token:
            headers["X-Browser-Token"] = token
        body = json.dumps(payload) if payload is not None else None
        conn.request(method, path, body=body, headers=headers)
        resp = conn.getresponse()
        data = json.loads(resp.read().decode("utf-8"))
        conn.close()
        return resp.status, data

    def test_health_open(self):
        status, body = self._req("GET", "/health")
        self.assertEqual(status, 200)
        self.assertTrue(body["ok"])

    def test_diagnose_requires_token(self):
        status, _ = self._req("POST", "/diagnose", {"html": CONTENT})
        self.assertEqual(status, 401)

    def test_diagnose_with_token(self):
        status, body = self._req("POST", "/diagnose",
                                 {"html": CONTENT, "url": "https://zatca.gov.sa/"}, token="test-token")
        self.assertEqual(status, 200)
        self.assertEqual(body["kind"], "content")

    def test_tabs_cap_returns_409_json(self):
        state = self.server.bridge_state
        for _ in range(state.tabs.max_tabs):
            state.tabs.create()
        status, body = self._req("POST", "/tabs", {"url": "https://zatca.gov.sa/"}, token="test-token")
        self.assertEqual(status, 409)
        self.assertIn("Tab limit", body["error"])

    def test_invalid_content_length_returns_400(self):
        import socket
        with socket.create_connection(("127.0.0.1", self.port), timeout=5) as sock:
            sock.sendall(
                b"POST /diagnose HTTP/1.1\r\nHost: 127.0.0.1\r\n"
                b"X-Browser-Token: test-token\r\nContent-Type: application/json\r\n"
                b"Content-Length: abc\r\n\r\n{}")
            sock.settimeout(5)
            resp = sock.recv(4096)
        self.assertTrue(resp.startswith(b"HTTP/"), resp[:80])
        self.assertIn(b"400", resp.split(b"\r\n")[0])

    def test_tabs_roundtrip(self):
        status, body = self._req("POST", "/tabs", {"url": "https://zatca.gov.sa/"}, token="test-token")
        self.assertEqual(status, 201)
        status, body = self._req("GET", "/tabs", token="test-token")
        self.assertEqual(len(body["tabs"]), 1)

    def test_navigate_live_requires_token(self):
        status, _ = self._req("POST", "/navigate-live", {"url": "https://zatca.gov.sa/x"})
        self.assertEqual(status, 401)

    def test_navigate_live_missing_url_400(self):
        status, body = self._req("POST", "/navigate-live", {}, token="test-token")
        self.assertEqual(status, 400)
        self.assertIn("url is required", body["error"])

    def test_navigate_live_policy_blocked_403(self):
        status, body = self._req("POST", "/navigate-live",
                                 {"url": "https://evil.example.com/x"}, token="test-token")
        self.assertEqual(status, 403)
        self.assertIn("blocked", body["error"])


if __name__ == "__main__":
    unittest.main()
