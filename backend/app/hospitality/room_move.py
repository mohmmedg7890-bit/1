"""Room move: relocate an in-house stay atomically after availability check."""
from __future__ import annotations

from ..core.errors import ConflictError


def move_room(service, tenant_id: str, reservation_id: str, new_unit_id: str):
    res = service.get(tenant_id, reservation_id)
    if res.status.value != "in_house":
        raise ConflictError("Only in-house stays can be moved between rooms")
    if new_unit_id == res.unit_id:
        return res
    unit = service.inventory.get_unit(tenant_id, new_unit_id)
    service._assert_available(tenant_id, unit, res.check_in, res.check_out)
    res.unit_id = new_unit_id
    return res
