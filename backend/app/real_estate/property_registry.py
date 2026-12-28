"""Property & unit registry (tenant-scoped)."""
from __future__ import annotations

from ..core.errors import ConflictError, NotFoundError
from .models import Property, PropertyUnit


class PropertyRegistry:
    def __init__(self):
        self.properties: dict[tuple[str, str], Property] = {}
        self.units: dict[tuple[str, str], PropertyUnit] = {}

    def add_property(self, prop: Property) -> Property:
        self.properties[(prop.tenant_id, prop.id)] = prop
        return prop

    def add_unit(self, unit: PropertyUnit) -> PropertyUnit:
        key = (unit.tenant_id, unit.unit_code)
        if key in self.units:
            raise ConflictError(f"Unit code {unit.unit_code} already exists for this tenant")
        self.units[key] = unit
        return unit

    def get_property(self, tenant_id: str, property_id: str) -> Property:
        prop = self.properties.get((str(tenant_id), str(property_id)))
        if prop is None:
            raise NotFoundError(f"Property not found: {property_id}")
        return prop

    def get_unit(self, tenant_id: str, unit_id: str) -> PropertyUnit:
        unit = self.units.get((str(tenant_id), str(unit_id)))
        if unit is None:
            raise NotFoundError(f"Unit not found: {unit_id}")
        return unit

    def units_of_property(self, tenant_id: str, property_id: str) -> list[PropertyUnit]:
        return [u for u in self.units.values()
                if u.tenant_id == str(tenant_id) and u.property_id == str(property_id)]
