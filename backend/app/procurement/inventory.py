"""Inventory with weighted-average cost; stock never goes negative silently."""
from __future__ import annotations
from decimal import Decimal

from ..core.errors import ValidationAppError
from ..core.money import ZERO, money


class Inventory:
    def __init__(self):
        self._stock: dict[tuple[str, str], dict] = {}  # (tenant,item) -> {qty, avg_cost}

    def apply(self, movement) -> dict:
        key = (str(movement.tenant_id), str(movement.item))
        current = self._stock.setdefault(key, {"qty": Decimal("0"), "avg_cost": ZERO})
        qty = Decimal(str(movement.qty_delta))
        new_qty = current["qty"] + qty
        if new_qty < 0:
            raise ValidationAppError(
                f"Stock for {movement.item} would go negative ({current['qty']} + {qty})",
                "المخزون لا يمكن أن يصبح سالباً")
        if qty > 0:
            total_cost = money(current["qty"] * current["avg_cost"] + qty * movement.unit_cost)
            current["avg_cost"] = money(total_cost / new_qty) if new_qty else ZERO
        current["qty"] = new_qty
        return {"item": movement.item, "qty": current["qty"], "avg_cost": current["avg_cost"],
                "value": money(current["qty"] * current["avg_cost"])}

    def on_hand(self, tenant_id: str, item: str) -> dict:
        current = self._stock.get((str(tenant_id), str(item)), {"qty": Decimal("0"), "avg_cost": ZERO})
        return {"item": item, "qty": current["qty"], "avg_cost": current["avg_cost"],
                "value": money(current["qty"] * current["avg_cost"])}
