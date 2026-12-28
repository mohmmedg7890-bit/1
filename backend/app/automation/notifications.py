"""Notification dispatch boundary (channels wired in integrations)."""
from __future__ import annotations
from dataclasses import dataclass, field

from ..core.ids import new_id


@dataclass
class Notification:
    tenant_id: str
    channel: str          # email|sms|whatsapp|in_app
    recipient_ref: str    # opaque reference; PII stays in the directory service
    subject: str = ""
    body: str = ""
    status: str = "queued"
    id: str = field(default_factory=lambda: new_id("notif"))


class NotificationQueue:
    def __init__(self):
        self.items: dict[str, Notification] = {}
        self.sent: list[Notification] = []

    def enqueue(self, notification: Notification) -> Notification:
        self.items[notification.id] = notification
        return notification

    def dispatch(self, sender_fn) -> dict:
        """sender_fn(notification) -> True on success. Failures stay queued."""
        sent, failed = 0, 0
        for note in list(self.items.values()):
            try:
                if sender_fn(note):
                    note.status = "sent"
                    self.sent.append(note)
                    del self.items[note.id]
                    sent += 1
                else:
                    failed += 1
            except Exception:
                failed += 1
        return {"sent": sent, "failed": failed, "remaining": len(self.items)}
