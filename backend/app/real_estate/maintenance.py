"""Property maintenance requests and cost approval trail."""
from __future__ import annotations
from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum

from ..core.ids import new_id
from ..core.money import money


class MaintenanceStatus(str, Enum):
    OPEN = "open"
    APPROVED = "approved"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    CANCELLED = "cancelled"


@dataclass
class MaintenanceTask:
    tenant_id: str
    property_id: str
    title: str
    estimated_cost: Decimal = Decimal("0")
    actual_cost: Decimal | None = None
    unit_id: str = ""
    status: MaintenanceStatus = MaintenanceStatus.OPEN
    id: str = field(default_factory=lambda: new_id("maint"))

    def __post_init__(self):
        self.estimated_cost = money(self.estimated_cost)
        if self.actual_cost is not None:
            self.actual_cost = money(self.actual_cost)


def approve(task: MaintenanceTask, approver: str, budget_limit=None) -> MaintenanceTask:
    if budget_limit is not None and task.estimated_cost > money(budget_limit):
        from ..core.errors import PermissionDeniedError
        raise PermissionDeniedError(
            f"Estimated cost {task.estimated_cost} exceeds approval limit {budget_limit}")
    task.status = MaintenanceStatus.APPROVED
    return task
