"""Loopback HTTP bridge between the web UI and the local agent.

Binds 127.0.0.1 only and requires the per-run token header — the cloud
backend never talks to this bridge directly; the operator's browser does."""
from __future__ import annotations
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

try:
    from .dom_reader import read_dom
except ImportError:
    from dom_reader import read_dom
try:
    from .navigation import NavigationPolicy
except ImportError:
    from navigation import NavigationPolicy
try:
    from .page_diagnostics import diagnose_snapshot
except ImportError:
    from page_diagnostics import diagnose_snapshot
try:
    from .session_security import assert_loopback_host, new_token, token_valid
except ImportError:
    from session_security import assert_loopback_host, new_token, token_valid


def make_handler(policy: NavigationPolicy, token: str):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):  # keep local logs quiet
            pass

        def _json(self, code: int, payload: dict):
            body = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if not token_valid(self.headers.get("X-Browser-Agent-Token", ""), token):
                return self._json(401, {"error": "invalid or missing bridge token"})
            if self.path == "/health":
                return self._json(200, {"ok": True, "mode": "diagnostics"})
            return self._json(404, {"error": "not found"})

        def do_POST(self):
            if not token_valid(self.headers.get("X-Browser-Agent-Token", ""), token):
                return self._json(401, {"error": "invalid or missing bridge token"})
            length = int(self.headers.get("Content-Length", "0") or 0)
            raw = self.rfile.read(length) if length else b""
            try:
                payload = json.loads(raw.decode("utf-8")) if raw else {}
            except Exception:
                return self._json(400, {"error": "invalid JSON"})
            if self.path == "/diagnose":
                html = str(payload.get("html", ""))
                snapshot = read_dom(html)
                diagnosis = diagnose_snapshot(snapshot, text=html)
                return self._json(200, diagnosis.to_dict())
            return self._json(404, {"error": "not found"})

    return Handler


def serve_forever(policy: NavigationPolicy | None = None, port: int = 8765) -> None:
    assert_loopback_host("127.0.0.1")
    token = new_token()
    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(policy or NavigationPolicy(), token))
    print(f"Browser agent bridge on 127.0.0.1:{port} (token issued for this run)")
    print(f"X-Browser-Agent-Token: {token}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()
