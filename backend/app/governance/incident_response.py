"""Incident lifecycle: open -> contained -> investigating -> resolved."""
from __future__ import annotations
from dataclasses import dataclass, field

from ..core.errors import InvalidTransitionError
from ..core.ids import new_id
from ..core.time import now_utc
from .kill_switch import KillSwitch

_TRANSITIONS = {
    "open": {"contained", "investigating"},
    "contained": {"investigating", "resolved"},
    "investigating": {"resolved", "contained"},
    "resolved": set(),
}


@dataclass
class Incident:
    title: str
    tenant_id: str = ""
    severity: str = "medium"
    status: str = "open"
    actions_taken: list = field(default_factory=list)
    id: str = field(default_factory=lambda: new_id("inc"))
    created_at: object = field(default_factory=now_utc)


class IncidentResponse:
    def __init__(self, kill_switch: KillSwitch | None = None):
        self.incidents: dict[str, Incident] = {}
        self.kill_switch = kill_switch or KillSwitch()

    def open_incident(self, title: str, tenant_id: str = "", severity: str = "medium") -> Incident:
        incident = Incident(title=title, tenant_id=str(tenant_id), severity=severity)
        self.incidents[incident.id] = incident
        return incident

    def transition(self, incident_id: str, target: str, note: str = "") -> Incident:
        incident = self.incidents.get(incident_id)
        if incident is None:
            from ..core.errors import NotFoundError
            raise NotFoundError(f"Incident not found: {incident_id}")
        if target not in _TRANSITIONS.get(incident.status, set()):
            raise InvalidTransitionError(f"Illegal incident transition {incident.status} -> {target}")
        incident.status = target
        if target == "contained":
            self.kill_switch.trip(tenant_id=incident.tenant_id)
            incident.actions_taken.append("Kill switch tripped for tenant; sensitive actions halted.")
        if note:
            incident.actions_taken.append(note)
        return incident
