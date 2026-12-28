"""Bridge API contract catalog (single source for UI + docs)."""
from __future__ import annotations

ENDPOINTS = {
    "GET /health": "Bridge liveness (no token needed)",
    "GET /": "Operator web UI (static)",
    "GET /static/style.css": "UI stylesheet",
    "GET /static/app.js": "UI client script",
    "POST /diagnose": "Read-only diagnosis of supplied page HTML {html, url} (token required)",
    "GET /tabs": "List registered tabs (token required)",
    "POST /tabs": "Create a tab {session_id, url, title} (token required)",
    "POST /preview": "Build an action preview {plan, html, url} (token required)",
}


def endpoint_catalog() -> dict:
    return {"service": "abu_ali_browser.bridge", "version": 1, "endpoints": ENDPOINTS}
