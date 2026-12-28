"""Abu Ali platform client.

Configuration is environment-only (ABU_ALI_BASE_URL / ABU_ALI_BRIDGE_TOKEN).
Unconfigured clients fail loudly; transports are injectable for tests so
no network is needed to verify payload contracts."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

from .events import SCHEMA_VERSION, build_event


class IntegrationNotConfigured(RuntimeError):
    pass


class AbuAliClient:
    def __init__(self, base_url: str | None = None, token: str | None = None, transport=None):
        self.base_url = (base_url if base_url is not None else os.environ.get("ABU_ALI_BASE_URL", "")).rstrip("/")
        self.token = token if token is not None else os.environ.get("ABU_ALI_BRIDGE_TOKEN", "")
        self.transport = transport  # callable(path, payload, headers) -> dict

    def _require(self, path_hint: str = "") -> None:
        if self.transport is None and (not self.base_url or not self.token):
            raise IntegrationNotConfigured(
                "Abu Ali integration is not configured (ABU_ALI_BASE_URL/ABU_ALI_BRIDGE_TOKEN)")

    def post(self, path: str, payload: dict) -> dict:
        self._require(path)
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = "Bearer " + self.token
        if self.transport is not None:
            return self.transport(path, payload, headers)
        request = urllib.request.Request(self.base_url + path,
                                         data=json.dumps(payload).encode("utf-8"),
                                         headers=headers, method="POST")
        try:
            with urllib.request.urlopen(request, timeout=30) as resp:  # noqa: S310 - configured platform URL
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raise RuntimeError(f"Abu Ali platform error {exc.code}: {exc.reason}") from exc

    def send_diagnostic(self, report: dict) -> dict:
        return self.post("/api/browser/diagnostics", build_event("diagnostic_completed", report))

    def send_evidence(self, evidence: dict) -> dict:
        return self.post("/api/browser/evidence", build_event("evidence_captured", evidence))

    def request_handoff(self, reason: str, url: str = "", evidence_refs: list | None = None) -> dict:
        payload = {"reason": reason, "url": url, "evidence_refs": list(evidence_refs or []),
                   "schema": SCHEMA_VERSION}
        return self.post("/api/browser/handoffs", build_event("handoff_requested", payload))
