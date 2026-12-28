"""Hotel KPIs with guarded denominators: occupancy, ADR, RevPAR, GOPPAR.

Definitions are explicit (spec: metrics 'وفق تعريفات'):
- Occupancy = room-nights sold / room-nights available
- ADR = room revenue / rooms sold
- RevPAR = room revenue / room-nights available (= ADR x occupancy)
- GOPPAR = gross operating profit / room-nights available
Missing inputs yield None + a data-gap note, never a fabricated zero."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import money


def compute_metrics(rooms_total: int, rooms_sold_nights, room_revenue, gross_operating_profit=None) -> dict:
    available = Decimal(str(rooms_total))
    sold = Decimal(str(rooms_sold_nights))
    revenue = money(room_revenue)
    gaps = []
    occupancy = adr = revpar = goppar = None
    if available > 0:
        occupancy = (sold / available)
        revpar = money(revenue / available)
    else:
        gaps.append("available room-nights missing or zero")
    if sold > 0:
        adr = money(revenue / sold)
    else:
        gaps.append("rooms sold missing or zero")
    if gross_operating_profit is not None and available > 0:
        goppar = money(money(gross_operating_profit) / available)
    elif gross_operating_profit is None:
        gaps.append("gross operating profit not supplied")
    return {"occupancy_rate": (round(float(occupancy), 4) if occupancy is not None else None),
            "adr": adr, "revpar": revpar, "goppar": goppar,
            "available_room_nights": int(available) if available == int(available) else str(available),
            "data_gaps": gaps}
