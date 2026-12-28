"""Action limits: amount ceilings, rate/count caps per tenant and actor."""
from __future__ import annotations
from collections import defaultdict
from dataclasses import dataclass, field
from decimal import Decimal

from ..core.errors import PermissionDeniedError
from ..core.money import money


@dataclass
class ActionLimits:
    tenant_id: str = ""
    max_single_amount: Decimal | None = None
    daily_count_limit: int | None = None
    _counts: dict = field(default_factory=lambda: defaultdict(int))

    def check(self, action: str, amount=None, actor: str = "") -> None:
        if self.max_single_amount is not None and amount not in (None, ""):
            if money(amount) > money(self.max_single_amount):
                raise PermissionDeniedError(
                    f"Amount {amount} exceeds single-action limit {self.max_single_amount} for {action}",
                    "المبلغ يتجاوز حد الإجراء الواحد المسموح")
        if self.daily_count_limit is not None:
            key = (str(self.tenant_id), str(actor), str(action), str(now_day()))
            if self._counts[key] >= self.daily_count_limit:
                raise PermissionDeniedError(f"Daily action limit reached for {action}",
                                            "تم بلوغ الحد اليومي للإجراءات")

    def record(self, action: str, actor: str = "") -> int:
        key = (str(self.tenant_id), str(actor), str(action), str(now_day()))
        self._counts[key] += 1
        return self._counts[key]


def now_day():
    from ..core.time import business_today
    return business_today()
