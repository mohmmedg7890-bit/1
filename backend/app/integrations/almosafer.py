"""almosafer channel connector.

Credentials: ALMOSAFER_* env vars only. Transport is injectable for
tests; production uses a JSON HTTP POST through the configured endpoint."""
from __future__ import annotations
import json
import urllib.request

from ..core.errors import ConfigurationError
from .contracts import ConnectorConfig, SyncResult, dedup_by_external_id


class AlmosaferConnector:
    name = "almosafer"
    config = ConnectorConfig(name="almosafer", required_env=[
        "ALMOSAFER_API_KEY", "ALMOSAFER_PROPERTY_ID"])

    def __init__(self, transport=None):
        self.transport = transport  # callable(payload)->list[dict] for tests

    def _fetch(self, since: str = "") -> list[dict]:
        creds = self.config.require_credentials()
        if self.transport is not None:
            return self.transport({"since": since, "property_id": creds["ALMOSAFER_PROPERTY_ID"]})
        url = creds.get("ALMOSAFER_BASE_URL", "")
        if not url:
            raise ConfigurationError(f"Connector {self.name} has no endpoint configured")
        request = urllib.request.Request(url, data=json.dumps({"since": since}).encode("utf-8"),
                                         headers={"Authorization": "Bearer " + creds["ALMOSAFER_API_KEY"],
                                                  "Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=30) as resp:  # noqa: S310 - configured endpoint
            return json.loads(resp.read().decode("utf-8"))

    def list_reservations(self, since: str = "") -> list[dict]:
        raw = self._fetch(since)
        out = []
        for item in raw or []:
            out.append({
                "external_id": str(item.get("id") or item.get("reference") or ""),
                "source": "almosafer",
                "guest_name": item.get("guest_name") or item.get("guest") or "",
                "check_in": item.get("check_in") or item.get("arrival") or "",
                "check_out": item.get("check_out") or item.get("departure") or "",
                "nightly_rate": item.get("nightly_rate") or item.get("rate_per_night") or 0,
                "guests": item.get("guests") or item.get("pax") or 1,
            })
        return out

    def sync(self, seen_external_ids: set, since: str = "") -> SyncResult:
        records = self.list_reservations(since)
        fresh, dupes = dedup_by_external_id(records, seen_external_ids)
        return SyncResult(connector=self.name, fetched=len(records),
                          imported=len(fresh), duplicates=dupes)
