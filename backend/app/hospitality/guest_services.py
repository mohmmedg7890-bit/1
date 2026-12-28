"""Guest service requests and complaints with SLA flags."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import timedelta

from ..core.errors import InvalidTransitionError
from ..core.ids import new_id
from ..core.time import now_utc

_TRANSITIONS = {
    "open": {"in_progress", "closed"},
    "in_progress": {"closed"},
    "closed": set(),
}
_SLA_HOURS = {"low": 24, "normal": 8, "high": 2, "urgent": 0.5}


@dataclass
class GuestServiceRequest:
    tenant_id: str
    reservation_id: str
    title: str
    priority: str = "normal"
    status: str = "open"
    created_at: object = field(default_factory=now_utc)
    id: str = field(default_factory=lambda: new_id("gsr"))

    def sla_breached(self, at=None) -> bool:
        at = at or now_utc()
        if self.status == "closed":
            return False
        deadline = self.created_at + timedelta(hours=_SLA_HOURS.get(self.priority, 8))
        return at > deadline


class GuestServices:
    def __init__(self):
        self.requests: dict[str, GuestServiceRequest] = {}

    def open_request(self, tenant_id, reservation_id, title, priority="normal"):
        req = GuestServiceRequest(tenant_id=str(tenant_id), reservation_id=str(reservation_id),
                                  title=title, priority=priority)
        self.requests[req.id] = req
        return req

    def transition(self, request_id: str, target: str):
        req = self.requests.get(request_id)
        if req is None:
            from ..core.errors import NotFoundError
            raise NotFoundError(f"Guest service request not found: {request_id}")
        if target not in _TRANSITIONS.get(req.status, set()):
            raise InvalidTransitionError(f"Illegal transition {req.status} -> {target}")
        req.status = target
        return req
