"""Domain event contracts + in-memory bus (see also outbox.py)."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime

from .ids import new_id
from .time import now_utc


@dataclass
class DomainEvent:
    event_type: str
    tenant_id: str
    entity_type: str = ""
    entity_id: str = ""
    payload: dict = field(default_factory=dict)
    occurred_at: datetime = field(default_factory=now_utc)
    event_id: str = field(default_factory=lambda: new_id("evt"))

    def to_dict(self) -> dict:
        return {"event_id": self.event_id, "event_type": self.event_type,
                "tenant_id": self.tenant_id, "entity_type": self.entity_type,
                "entity_id": self.entity_id, "payload": self.payload,
                "occurred_at": self.occurred_at.isoformat()}


class EventBus:
    """Synchronous in-process bus. Production dispatch goes through the
    outbox (outbox.py) so events survive transaction rollback correctly."""

    def __init__(self):
        self._handlers: dict[str, list] = {}
        self.published: list[DomainEvent] = []

    def subscribe(self, event_type: str, handler) -> None:
        self._handlers.setdefault(event_type, []).append(handler)

    def publish(self, event: DomainEvent) -> DomainEvent:
        self.published.append(event)
        for handler in self._handlers.get(event.event_type, []):
            handler(event)
        return event
