"""Hotel maintenance requests: blocking repairs remove units from inventory."""
from __future__ import annotations

from ..core.errors import NotFoundError
from .models import MaintenanceRequest, UnitStatus


class HotelMaintenance:
    def __init__(self, inventory):
        self.inventory = inventory
        self.requests: dict[str, MaintenanceRequest] = {}

    def open_request(self, tenant_id: str, unit_id: str, title: str,
                     blocks_unit: bool = False, priority: str = "normal") -> MaintenanceRequest:
        req = MaintenanceRequest(tenant_id=tenant_id, unit_id=unit_id, title=title,
                                 blocks_unit=blocks_unit, priority=priority)
        self.requests[req.id] = req
        if blocks_unit:
            unit = self.inventory.get_unit(tenant_id, unit_id)
            unit.status = UnitStatus.MAINTENANCE
        return req

    def resolve(self, request_id: str) -> MaintenanceRequest:
        req = self.requests.get(request_id)
        if req is None:
            raise NotFoundError(f"Maintenance request not found: {request_id}")
        req.status = "resolved"
        if req.blocks_unit:
            unit = self.inventory.get_unit(req.tenant_id, req.unit_id)
            if unit.status is UnitStatus.MAINTENANCE:
                unit.status = UnitStatus.DIRTY  # needs housekeeping before sale
        return req
