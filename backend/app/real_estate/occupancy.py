"""Property occupancy (physical units leased / total units)."""
from __future__ import annotations


def occupancy(units: list, leases: list, as_of=None) -> dict:
    from datetime import date as _date
    as_of = _date.fromisoformat(as_of) if isinstance(as_of, str) else as_of
    leased_unit_ids = set()
    for lease in leases or []:
        if lease.status != "active":
            continue
        if as_of is not None and not (lease.start_date <= as_of <= lease.end_date):
            continue
        leased_unit_ids.add(lease.unit_id)
    total = len(units or [])
    leased = sum(1 for u in units or [] if u.id in leased_unit_ids)
    return {"total_units": total, "leased_units": leased,
            "occupancy_rate": round(leased / total, 4) if total else None}
