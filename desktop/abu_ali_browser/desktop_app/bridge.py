"""Loopback bridge between the operator UI and the local engine.

Binds 127.0.0.1 only. All data endpoints require the per-run token;
the cloud backend never talks to this bridge directly."""
from __future__ import annotations

import base64
import json
import os
import queue
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from ..audit_logs.store import AuditLog
from ..automation_engine.plans import ActionPlan
from ..automation_engine.preview import build_preview
from ..browser_core.engine import BrowserUnavailableError
from ..diagnostic_mode.diagnostics import diagnose_html, diagnose_snapshot_html
from ..security.policy import NavigationBlocked, NavigationPolicy, host_of
from ..security.tokens import assert_loopback_host, new_token, token_valid
from ..tabs_manager.registry import TabRegistry
from .config import AppConfig

_WEB_ROOT = Path(__file__).resolve().parent.parent / "user_interface" / "web"
_STATIC_TYPES = {".css": "text/css", ".js": "text/javascript", ".html": "text/html"}


class _LiveWorker:
    """Runs the Playwright sync API on a dedicated thread.

    Playwright's sync API is bound to the thread that starts it, while
    ThreadingHTTPServer serves each request on its own thread — so all
    live browsing is funneled through this single-owned worker queue.
    The engine starts lazily on first use and is retried per job, so a
    missing Chromium surfaces as a clean per-request error.
    """

    def __init__(self, profiles):
        self._profiles = profiles
        self._queue: queue.Queue = queue.Queue()
        self._thread: threading.Thread | None = None
        self._engine = None

    def _ensure_engine(self):
        if self._engine is None:
            from ..browser_core.engine import PlaywrightEngine

            headless = os.environ.get("ABU_ALI_BROWSER_HEADED") != "1"
            self._engine = PlaywrightEngine(headless=headless, profiles=self._profiles).start()
        return self._engine

    def _run(self):
        while True:
            job = self._queue.get()
            if job is None:
                break
            fn, box, done = job
            try:
                box.append(fn(self._ensure_engine()))
            except BaseException as exc:  # noqa: BLE001 - reported to the waiting request
                box.append(exc)
            finally:
                done.set()
        if self._engine is not None:
            try:
                self._engine.close()
            except Exception:
                pass
            self._engine = None

    def submit(self, fn, timeout: float = 120.0):
        if self._thread is None:
            self._thread = threading.Thread(target=self._run, daemon=True, name="abu-live-engine")
            self._thread.start()
        box: list = []
        done = threading.Event()
        self._queue.put((fn, box, done))
        if not done.wait(timeout):
            raise TimeoutError("live engine job timed out")
        result = box[0]
        if isinstance(result, BaseException):
            raise result
        return result

    def stop(self):
        if self._thread is not None:
            self._queue.put(None)
            self._thread.join(timeout=15)
            self._thread = None


class BridgeState:
    def __init__(self, config: AppConfig, token: str):
        self.config = config
        self.token = token
        self.tabs = TabRegistry()
        self.live = _LiveWorker(config.profiles)
        self.audit = AuditLog(str(config.profiles.audit_path()))

    def close(self) -> None:
        self.live.stop()


def make_handler(state: BridgeState):
    policy: NavigationPolicy = state.config.policy

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def _json(self, code: int, payload: dict):
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _authorized(self) -> bool:
            return token_valid(self.headers.get("X-Browser-Token", ""), state.token)

        def _read_json(self) -> dict:
            raw_len = self.headers.get("Content-Length", "0") or "0"
            try:
                length = int(raw_len)
            except (TypeError, ValueError):
                raise ValueError("invalid Content-Length") from None
            if length < 0:
                raise ValueError("invalid Content-Length")
            raw = self.rfile.read(length) if length else b""
            if not raw:
                return {}
            try:
                return json.loads(raw.decode("utf-8"))
            except Exception:
                return {}

        def do_GET(self):
            if self.path == "/health":
                return self._json(200, {"ok": True, "mode": "diagnostics", "service": "abu_ali_browser"})
            if self.path == "/":
                return self._static("index.html")
            if self.path.startswith("/static/"):
                return self._static(self.path.split("/", 2)[-1])
            if not self._authorized():
                return self._json(401, {"error": "invalid or missing bridge token"})
            if self.path == "/tabs":
                return self._json(200, {"tabs": [t.to_dict() for t in state.tabs.list()]})
            return self._json(404, {"error": "not found"})

        def _static(self, name: str):
            target = (_WEB_ROOT / name).resolve()
            if _WEB_ROOT.resolve() not in target.parents and target != _WEB_ROOT.resolve():
                return self._json(403, {"error": "static path escapes web root"})
            if not target.exists() or not target.is_file():
                return self._json(404, {"error": "not found"})
            body = target.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", _STATIC_TYPES.get(target.suffix, "application/octet-stream"))
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            if not self._authorized():
                return self._json(401, {"error": "invalid or missing bridge token"})
            try:
                payload = self._read_json()
            except ValueError:
                return self._json(400, {"error": "invalid Content-Length"})
            if self.path == "/diagnose":
                html = str(payload.get("html", ""))
                url = str(payload.get("url", ""))
                report = diagnose_html(html, url=url or "about:offline", policy=policy)
                return self._json(200, report.to_dict())
            if self.path == "/tabs":
                try:
                    tab = state.tabs.create(session_id=str(payload.get("session_id", "")),
                                            url=str(payload.get("url", "")),
                                            title=str(payload.get("title", "")))
                except RuntimeError as exc:
                    return self._json(409, {"error": str(exc)})
                return self._json(201, {"tab": tab.to_dict()})
            if self.path == "/preview":
                plan_data = payload.get("plan", {}) or {}
                plan = ActionPlan(kind=str(plan_data.get("kind", "navigate")),
                                  target_url=str(plan_data.get("target_url", "")),
                                  selector=str(plan_data.get("selector", "")),
                                  text=str(plan_data.get("text", "")),
                                  value=str(plan_data.get("value", "")),
                                  description=str(plan_data.get("description", "")))
                html = str(payload.get("html", ""))
                diagnosis = diagnose_snapshot_html(html, url=plan.target_url) if html else None
                preview = build_preview(plan, diagnosis=diagnosis, policy=policy)
                return self._json(200, preview.to_dict())
            if self.path == "/navigate-live":
                url = str(payload.get("url", "")).strip()
                if not url:
                    return self._json(400, {"error": "url is required"})
                try:
                    policy.assert_allowed(url)
                except NavigationBlocked as exc:
                    state.audit.record("bridge", "navigate_blocked", host_of(url), {"url": url})
                    return self._json(403, {"error": str(exc)})
                want_shot = bool(payload.get("screenshot"))

                def _job(engine):
                    snapshot = engine.get(url)
                    shot = engine.screenshot_bytes(snapshot.url) if want_shot else None
                    return snapshot, shot

                try:
                    snapshot, shot = state.live.submit(_job)
                except BrowserUnavailableError as exc:
                    return self._json(503, {"error": str(exc),
                                             "hint": "install playwright + chromium, or set ABU_ALI_CHROMIUM_PATH"})
                except TimeoutError:
                    return self._json(504, {"error": "live navigation timed out"})
                except Exception as exc:  # navigation/network errors from Chromium
                    return self._json(502, {"error": f"live navigation failed: {exc}"})
                report = diagnose_html(snapshot.html, url=snapshot.url or url, policy=policy).to_dict()
                report["live"] = True
                report["final_url"] = snapshot.url
                report["title"] = snapshot.title
                if shot is not None:
                    report["screenshot_png_b64"] = base64.b64encode(shot).decode("ascii")
                tab_id = str(payload.get("tab_id", ""))
                if tab_id:
                    try:
                        state.tabs.update(tab_id, url=snapshot.url, title=snapshot.title)
                    except LookupError:
                        pass
                state.audit.record("bridge", "navigate_live", host_of(snapshot.url or url),
                                   {"url": snapshot.url, "kind": report.get("kind", "")})
                return self._json(200, report)
            return self._json(404, {"error": "not found"})

    return Handler


def make_server(config: AppConfig, token: str | None = None, port: int | None = None) -> ThreadingHTTPServer:
    assert_loopback_host(config.bridge_host)
    token = token or config.token or new_token()
    state = BridgeState(config, token)
    server = ThreadingHTTPServer((config.bridge_host, port or config.bridge_port), make_handler(state))
    server.bridge_token = token  # type: ignore[attr-defined]
    server.bridge_state = state  # type: ignore[attr-defined]
    return server


def serve(config: AppConfig | None = None) -> None:
    config = config or AppConfig.from_env()
    assert_loopback_host(config.bridge_host)
    token = config.token or new_token()
    state = BridgeState(config, token)
    server = ThreadingHTTPServer((config.bridge_host, config.bridge_port), make_handler(state))
    print(f"Abu Ali Browser bridge on {config.bridge_host}:{config.bridge_port} (diagnostics mode)", flush=True)
    print(f"X-Browser-Token: {token}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()
    finally:
        state.close()
