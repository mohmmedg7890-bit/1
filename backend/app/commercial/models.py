"""Commercial records: rates, campaigns, leads, reviews."""
from __future__ import annotations
from dataclasses import dataclass, field
from decimal import Decimal

from ..core.ids import new_id
from ..core.money import ZERO, money


@dataclass
class RateObservation:
    channel: str
    room_type: str
    price: Decimal
    observed_at: object = None
    source_ref: str = ""

    def __post_init__(self):
        self.price = money(self.price)


@dataclass
class Campaign:
    name: str
    tenant_id: str = ""
    spend: Decimal = ZERO
    attributed_revenue: Decimal = ZERO
    status: str = "draft"
    id: str = field(default_factory=lambda: new_id("camp"))

    def __post_init__(self):
        self.spend = money(self.spend)
        self.attributed_revenue = money(self.attributed_revenue)


@dataclass
class Lead:
    name: str
    tenant_id: str = ""
    stage: str = "new"     # new|qualified|proposal|negotiation|won|lost
    value: Decimal = ZERO
    id: str = field(default_factory=lambda: new_id("lead"))

    def __post_init__(self):
        self.value = money(self.value)


@dataclass
class Review:
    platform: str
    rating: Decimal        # 1..5
    verified: bool = False  # only verified imports count (no manipulation)
    text: str = ""
    id: str = field(default_factory=lambda: new_id("review"))
