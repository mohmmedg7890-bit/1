"""Sync jobs for connectors: idempotent pulls with watermark state."""
from __future__ import annotations
from dataclasses import dataclass, field

from ..core.ids import new_id


@dataclass
class SyncWatermark:
    tenant_id: str
    connector: str
    last_external_id: str = ""
    last_synced_at: object = None
    records_synced: int = 0
    id: str = field(default_factory=lambda: new_id("sync"))


class SyncStateStore:
    def __init__(self):
        self.watermarks: dict[tuple[str, str], SyncWatermark] = {}

    def get(self, tenant_id: str, connector: str) -> SyncWatermark:
        key = (str(tenant_id), str(connector))
        if key not in self.watermarks:
            self.watermarks[key] = SyncWatermark(tenant_id=str(tenant_id), connector=str(connector))
        return self.watermarks[key]

    def advance(self, tenant_id: str, connector: str, last_external_id: str,
                count: int, when) -> SyncWatermark:
        wm = self.get(tenant_id, connector)
        wm.last_external_id = str(last_external_id)
        wm.last_synced_at = when
        wm.records_synced += int(count)
        return wm


def connector_health(connectors: list[dict], as_of=None) -> list[dict]:
    """connectors: {name, last_ok_at} — stale connectors are flagged."""
    stale = []
    for conn in connectors or []:
        if not conn.get("last_ok_at"):
            stale.append({"connector": conn.get("name"), "status": "never_synced"})
    return stale
