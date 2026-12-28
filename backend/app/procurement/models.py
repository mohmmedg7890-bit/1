"""Procurement records."""
from __future__ import annotations
from dataclasses import dataclass, field
from decimal import Decimal

from ..core.ids import new_id
from ..core.money import ZERO, money


@dataclass
class Supplier:
    name: str
    tenant_id: str = ""
    vat_number: str = ""
    id: str = field(default_factory=lambda: new_id("supplier"))


@dataclass
class PurchaseOrder:
    tenant_id: str
    supplier_id: str
    lines: list = field(default_factory=list)   # {item, qty, unit_price}
    status: str = "draft"                        # draft|approved|received|closed
    id: str = field(default_factory=lambda: new_id("po"))

    def total(self) -> Decimal:
        return money(sum((Decimal(str(l.get("qty", 0))) * money(l.get("unit_price", 0))
                          for l in self.lines or []), ZERO))


@dataclass
class GoodsReceipt:
    tenant_id: str
    po_id: str
    lines: list = field(default_factory=list)    # {item, qty_received}
    id: str = field(default_factory=lambda: new_id("grn"))


@dataclass
class StockMovement:
    tenant_id: str
    item: str
    qty_delta: Decimal
    unit_cost: Decimal = ZERO
    kind: str = "in"           # in|out|adjustment
    id: str = field(default_factory=lambda: new_id("stock"))

    def __post_init__(self):
        self.qty_delta = Decimal(str(self.qty_delta))
        self.unit_cost = money(self.unit_cost)
