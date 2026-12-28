"""Facility registry (tenant-scoped)."""
from __future__ import annotations

from ..core.errors import NotFoundError
from .models import Facility


class FacilityRegistry:
    def __init__(self):
        self.facilities: dict[tuple[str, str], Facility] = {}

    def add(self, facility: Facility) -> Facility:
        self.facilities[(facility.tenant_id, facility.id)] = facility
        return facility

    def get(self, tenant_id: str, facility_id: str) -> Facility:
        facility = self.facilities.get((str(tenant_id), str(facility_id)))
        if facility is None:
            raise NotFoundError(f"Facility not found: {facility_id}")
        return facility

    def list_for_tenant(self, tenant_id: str) -> list[Facility]:
        return [f for (t, _), f in self.facilities.items() if t == str(tenant_id)]
