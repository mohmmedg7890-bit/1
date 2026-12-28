"""Per-connector sync watermarks (delegates to automation store shape)."""
from __future__ import annotations

from ..automation.sync_jobs import SyncStateStore


class IntegrationSyncState:
    def __init__(self):
        self.store = SyncStateStore()

    def last_external_id(self, tenant_id: str, connector: str) -> str:
        return self.store.get(tenant_id, connector).last_external_id

    def advance(self, tenant_id: str, connector: str, last_external_id: str,
                count: int, when) -> None:
        self.store.advance(tenant_id, connector, last_external_id, count, when)
