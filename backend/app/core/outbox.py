"""Transactional outbox: enqueue inside the transaction, dispatch after commit."""
from __future__ import annotations
from dataclasses import dataclass, field

from .events import DomainEvent
from .ids import new_id
from .time import now_utc


@dataclass
class OutboxMessage:
    event: DomainEvent
    message_id: str = field(default_factory=lambda: new_id("outbox"))
    attempts: int = 0
    sent_at: object = None
    last_error: str = ""

    @property
    def pending(self) -> bool:
        return self.sent_at is None


class Outbox:
    def __init__(self):
        self.messages: list[OutboxMessage] = []

    def enqueue(self, event: DomainEvent) -> OutboxMessage:
        msg = OutboxMessage(event=event)
        self.messages.append(msg)
        return msg

    def pending_messages(self) -> list[OutboxMessage]:
        return [m for m in self.messages if m.pending]

    def dispatch_pending(self, sender, max_attempts: int = 5) -> dict:
        """Call `sender(event)` for each pending message; failures retry
        up to max_attempts then stay pending for the dead-letter flow."""
        sent = failed = 0
        for msg in self.pending_messages():
            if msg.attempts >= max_attempts:
                continue
            try:
                sender(msg.event)
                msg.sent_at = now_utc()
                sent += 1
            except Exception as exc:  # sender errors must not lose the event
                msg.attempts += 1
                msg.last_error = str(exc)
                failed += 1
        return {"sent": sent, "failed": failed,
                "pending": len(self.pending_messages())}
