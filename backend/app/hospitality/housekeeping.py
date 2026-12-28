"""Housekeeping workflow: dirty -> cleaning -> inspected -> available."""
from __future__ import annotations

from ..core.errors import InvalidTransitionError
from ..core.state_machine import StateMachine
from .models import HousekeepingTask, UnitStatus

_TASK_MACHINE = StateMachine({
    "pending": {"in_progress", "cancelled"},
    "in_progress": {"done"},
    "done": {"inspected"},
    "inspected": set(),
    "cancelled": set(),
}, initial="pending")


class HousekeepingService:
    def __init__(self, inventory):
        self.inventory = inventory
        self.tasks: dict[str, HousekeepingTask] = {}

    def create_task(self, tenant_id: str, unit_id: str, assigned_to: str = "") -> HousekeepingTask:
        unit = self.inventory.get_unit(tenant_id, unit_id)
        task = HousekeepingTask(tenant_id=tenant_id, unit_id=unit_id, assigned_to=assigned_to)
        self.tasks[task.id] = task
        unit.status = UnitStatus.DIRTY
        return task

    def transition(self, task_id: str, target: str) -> HousekeepingTask:
        task = self.tasks.get(task_id)
        if task is None:
            from ..core.errors import NotFoundError
            raise NotFoundError(f"Housekeeping task not found: {task_id}")
        _TASK_MACHINE.move(task, target, field="status")
        unit = self.inventory.get_unit(task.tenant_id, task.unit_id)
        if task.status == "in_progress":
            unit.status = UnitStatus.CLEANING
        elif task.status == "inspected":
            unit.status = UnitStatus.AVAILABLE
        return task
