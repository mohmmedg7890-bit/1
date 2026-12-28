"""Connector health reporting."""
from __future__ import annotations
from datetime import datetime

from ..core.time import now_utc


class ConnectorHealth:
    def __init__(self):
        self.last_ok: dict[tuple[str, str], object] = {}
        self.last_error: dict[tuple[str, str], str] = {}

    def record_success(self, tenant_id: str, name: str, when=None) -> None:
        self.last_ok[(str(tenant_id), name)] = when or now_utc()
        self.last_error.pop((str(tenant_id), name), None)

    def record_failure(self, tenant_id: str, name: str, error: str) -> None:
        self.last_error[(str(tenant_id), name)] = str(error)

    def report(self, tenant_id: str, names: list[str]) -> list[dict]:
        rows = []
        for name in names:
            key = (str(tenant_id), name)
            rows.append({"connector": name,
                         "status": ("degraded" if key in self.last_error
                                    else ("ok" if key in self.last_ok else "unknown")),
                         "last_ok_at": str(self.last_ok[key]) if key in self.last_ok else None,
                         "last_error": self.last_error.get(key, "")})
        return rows
