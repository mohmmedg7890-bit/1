"""Per-tenant context/memory store with hard separation between tenants."""
from __future__ import annotations
from dataclasses import dataclass, field

from ..core.errors import PermissionDeniedError
from ..core.time import now_utc


@dataclass
class ContextEntry:
    tenant_id: str
    key: str
    value: str
    created_at: object = field(default_factory=now_utc)


class TenantContextStore:
    def __init__(self):
        self._data: dict[str, dict[str, ContextEntry]] = {}

    def put(self, tenant_id: str, key: str, value: str) -> ContextEntry:
        entry = ContextEntry(tenant_id=str(tenant_id), key=key, value=value)
        self._data.setdefault(str(tenant_id), {})[key] = entry
        return entry

    def get(self, tenant_id: str, key: str, requesting_tenant: str | None = None) -> ContextEntry | None:
        if requesting_tenant is not None and str(requesting_tenant) != str(tenant_id):
            raise PermissionDeniedError("Cross-tenant context access denied",
                                        "تم رفض الوصول لسياق منشأة أخرى")
        return self._data.get(str(tenant_id), {}).get(key)

    def recall(self, tenant_id: str, prefix: str = "") -> list[ContextEntry]:
        entries = self._data.get(str(tenant_id), {}).values()
        return [e for e in entries if e.key.startswith(prefix)]
