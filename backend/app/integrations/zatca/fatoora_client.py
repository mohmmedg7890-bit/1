"""FATOORA API client (clearance + reporting) with env-only credentials.

Endpoints follow the public Phase-2 API shape; base URL comes from the
environment (sandbox vs production per ZATCA guidance)."""
from __future__ import annotations
import json
import os
import urllib.request
import urllib.error

from ...core.errors import ConfigurationError


class ZatcaApiError(Exception):
    def __init__(self, status: int, body: str):
        super().__init__(f"ZATCA API error {status}: {body[:200]}")
        self.status = status
        self.body = body


class FatooraClient:
    def __init__(self, base_url: str | None = None, token: str | None = None, transport=None):
        self.base_url = (base_url or os.environ.get("ZATCA_BASE_URL", "")).rstrip("/")
        self.token = token or os.environ.get("ZATCA_TOKEN", "")
        self.transport = transport  # callable(method,path,body,headers)->(status,dict) for tests

    def _require(self):
        if self.transport is None and (not self.base_url or not self.token):
            raise ConfigurationError("ZATCA client not configured (ZATCA_BASE_URL/ZATCA_TOKEN)")

    def _post(self, path: str, body: dict) -> dict:
        self._require()
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if self.token:
            headers["Authorization"] = "Bearer " + self.token
        if self.transport is not None:
            status, payload = self.transport("POST", path, body, headers)
        else:
            request = urllib.request.Request(self.base_url + path,
                                             data=json.dumps(body).encode("utf-8"),
                                             headers=headers, method="POST")
            try:
                with urllib.request.urlopen(request, timeout=60) as resp:  # noqa: S310 - configured ZATCA endpoint
                    status, payload = resp.status, json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                raise ZatcaApiError(exc.code, exc.read().decode("utf-8", "replace"))
        if status >= 400:
            raise ZatcaApiError(status, json.dumps(payload)[:400])
        return payload

    def clearance(self, invoice_xml_b64: str, uuid: str, icv: int, pih: str) -> dict:
        """B2B clearance (invoice must be cleared BEFORE issuing)."""
        return self._post("/invoices/clearance/single", {
            "invoiceHash": _sha256_b64_from_b64(invoice_xml_b64),
            "uuid": uuid, "invoice": invoice_xml_b64,
            "invoiceCounterValue": icv, "previousInvoiceHash": pih})

    def reporting(self, invoice_xml_b64: str, uuid: str, icv: int, pih: str) -> dict:
        """B2C reporting (within the mandated window after issuing)."""
        return self._post("/invoices/reporting/single", {
            "invoiceHash": _sha256_b64_from_b64(invoice_xml_b64),
            "uuid": uuid, "invoice": invoice_xml_b64,
            "invoiceCounterValue": icv, "previousInvoiceHash": pih})


def _sha256_b64_from_b64(xml_b64: str) -> str:
    import base64 as _b64
    import hashlib as _hl
    return _b64.b64encode(_hl.sha256(_b64.b64decode(xml_b64)).digest()).decode("ascii")
