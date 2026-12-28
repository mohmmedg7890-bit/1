"""Lease lifecycle: creation with overlap guard, termination, expiry."""
from __future__ import annotations
from datetime import date

from ..core.errors import ConflictError, NotFoundError
from .models import Lease


def _d(v):
    return v if isinstance(v, date) else date.fromisoformat(str(v))


class LeaseService:
    def __init__(self):
        self.leases: dict[tuple[str, str], Lease] = {}

    def _active_on_unit(self, tenant_id, unit_id):
        return [l for l in self.leases.values()
                if l.tenant_id == str(tenant_id) and l.unit_id == str(unit_id) and l.status == "active"]

    def create(self, lease: Lease) -> Lease:
        for other in self._active_on_unit(lease.tenant_id, lease.unit_id):
            if other.id != lease.id and other.start_date < lease.end_date and lease.start_date < other.end_date:
                raise ConflictError(f"Unit already leased by {other.id} for an overlapping period")
        self.leases[(lease.tenant_id, lease.id)] = lease
        return lease

    def get(self, tenant_id: str, lease_id: str) -> Lease:
        lease = self.leases.get((str(tenant_id), str(lease_id)))
        if lease is None:
            raise NotFoundError(f"Lease not found: {lease_id}")
        return lease

    def terminate(self, tenant_id: str, lease_id: str, reason: str = "") -> Lease:
        lease = self.get(tenant_id, lease_id)
        lease.status = "terminated"
        _ = reason
        return lease

    def expire_due(self, tenant_id: str, as_of) -> list[Lease]:
        as_of = _d(as_of)
        expired = []
        for lease in self.leases.values():
            if lease.tenant_id == str(tenant_id) and lease.status == "active" and lease.end_date < as_of:
                lease.status = "expired"
                expired.append(lease)
        return expired
