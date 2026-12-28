"""Tourism complaints workflow."""
from __future__ import annotations
from dataclasses import dataclass, field

from ..core.errors import InvalidTransitionError, NotFoundError
from ..core.ids import new_id

_TRANSITIONS = {"open": {"investigating", "closed"}, "investigating": {"closed"}, "closed": set()}


@dataclass
class TourismComplaint:
    facility_id: str
    summary: str
    status: str = "open"
    resolution: str = ""
    id: str = field(default_factory=lambda: new_id("complaint"))


class Complaints:
    def __init__(self):
        self.items: dict[str, TourismComplaint] = {}

    def open_complaint(self, facility_id: str, summary: str) -> TourismComplaint:
        complaint = TourismComplaint(facility_id=str(facility_id), summary=summary)
        self.items[complaint.id] = complaint
        return complaint

    def transition(self, complaint_id: str, target: str, resolution: str = "") -> TourismComplaint:
        complaint = self.items.get(complaint_id)
        if complaint is None:
            raise NotFoundError(f"Complaint not found: {complaint_id}")
        if target not in _TRANSITIONS.get(complaint.status, set()):
            raise InvalidTransitionError(f"Illegal transition {complaint.status} -> {target}")
        complaint.status = target
        if resolution:
            complaint.resolution = resolution
        return complaint
