"""Stay extension with availability re-check and charge calculation."""
from __future__ import annotations
from datetime import date
from decimal import Decimal

from ..core.errors import ConflictError
from ..core.money import money


def extend_stay(service, tenant_id: str, reservation_id: str, new_check_out) -> dict:
    res = service.get(tenant_id, reservation_id)
    if isinstance(new_check_out, str):
        new_check_out = date.fromisoformat(new_check_out)
    if new_check_out <= res.check_out:
        raise ConflictError("Extension must move check-out later")
    unit = service.inventory.get_unit(tenant_id, res.unit_id)
    # extension window [old_checkout, new_checkout) must be conflict-free
    service._assert_available(tenant_id, unit, res.check_out, new_check_out)
    extra_nights = (new_check_out - res.check_out).days
    res.check_out = new_check_out
    return {"reservation": res, "extra_nights": extra_nights,
            "extra_charge": money(res.nightly_rate * extra_nights)}
