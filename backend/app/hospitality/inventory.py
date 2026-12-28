"""Room-unit inventory registry."""
from __future__ import annotations

from ..core.errors import NotFoundError
from .models import RoomUnit, UnitStatus


class HotelInventory:
    def __init__(self):
        self.units: dict[tuple[str, str], RoomUnit] = {}

    def add_unit(self, unit: RoomUnit) -> RoomUnit:
        key = (unit.tenant_id, unit.room_number)
        if key in self.units:
            from ..core.errors import ConflictError
            raise ConflictError(f"Room number {unit.room_number} already exists for this tenant")
        self.units[key] = unit
        return unit

    def get_unit(self, tenant_id: str, unit_id: str) -> RoomUnit:
        for unit in self.units.values():
            if unit.tenant_id == str(tenant_id) and unit.id == unit_id:
                return unit
        raise NotFoundError(f"Unit not found: {unit_id}")

    def units_for_tenant(self, tenant_id: str) -> list[RoomUnit]:
        return [u for u in self.units.values() if u.tenant_id == str(tenant_id)]

    def set_status(self, tenant_id: str, unit_id: str, status) -> RoomUnit:
        unit = self.get_unit(tenant_id, unit_id)
        unit.status = UnitStatus(status) if isinstance(status, str) else status
        return unit
