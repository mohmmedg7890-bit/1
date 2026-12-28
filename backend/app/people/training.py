"""Training records and completion tracking."""
from __future__ import annotations
from dataclasses import dataclass, field

from ..core.ids import new_id


@dataclass
class TrainingCourse:
    title: str
    mandatory: bool = False
    validity_days: int | None = None
    id: str = field(default_factory=lambda: new_id("course"))


@dataclass
class TrainingRecord:
    employee_id: str
    course_id: str
    completed_on: object = None
    expires_on: object = None
    id: str = field(default_factory=lambda: new_id("training"))


def is_current(record: TrainingRecord, as_of) -> bool:
    if record.completed_on is None:
        return False
    if record.expires_on is None:
        return True
    return str(as_of) <= str(record.expires_on)


def overdue_trainings(records: list, as_of) -> list[TrainingRecord]:
    return [r for r in records or [] if not is_current(r, as_of)]
