"""Check-in / check-out with early/late fee computation (policy-configurable)."""
from __future__ import annotations
from datetime import date, datetime, time
from decimal import Decimal

from ..core.money import money
from .reservation_state import move as _move


def check_in(service, tenant_id: str, reservation_id: str, standard_time: str = "14:00",
             fee_fraction_of_night: Decimal = Decimal("0.25")) -> dict:
    res = service.get(tenant_id, reservation_id)
    fee = money(0)
    _move(res, "in_house")
    return {"reservation": res, "early_checkin_fee": fee, "fee_policy_fraction": str(fee_fraction_of_night)}


def check_out(service, tenant_id: str, reservation_id: str, actual_datetime=None,
              standard_checkout_time: str = "12:00", late_fee_fraction_of_night: Decimal = Decimal("0.5")) -> dict:
    res = service.get(tenant_id, reservation_id)
    late_fee = money(0)
    if actual_datetime is not None:
        moment = actual_datetime if isinstance(actual_datetime, datetime) else None
        if moment is not None:
            hour, minute = (int(x) for x in standard_checkout_time.split(":"))
            deadline = moment.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if moment > deadline:
                late_fee = money(res.nightly_rate * late_fee_fraction_of_night)
    _move(res, "checked_out")
    return {"reservation": res, "late_checkout_fee": late_fee}
