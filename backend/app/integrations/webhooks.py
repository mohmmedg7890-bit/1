"""Webhook intake: HMAC verification + idempotent event handling."""
from __future__ import annotations
import hashlib
import hmac
import json
from dataclasses import dataclass, field

from ..core.ids import new_id


def verify_signature(secret: str, raw_body: bytes, signature_hex: str) -> bool:
    expected = hmac.new(str(secret).encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, str(signature_hex or "").lower())


@dataclass
class WebhookEvent:
    connector: str
    kind: str
    payload: dict = field(default_factory=dict)
    idempotency_key: str = ""
    id: str = field(default_factory=lambda: new_id("wh"))


class WebhookInbox:
    def __init__(self):
        self.events: dict[str, WebhookEvent] = {}
        self._seen_keys: set[tuple[str, str]] = set()

    def receive(self, connector: str, kind: str, payload: dict,
                idempotency_key: str = "") -> tuple[WebhookEvent, bool]:
        """Returns (event, is_new). Duplicates return the original event."""
        if idempotency_key:
            dedup = (str(connector), str(idempotency_key))
            if dedup in self._seen_keys:
                existing = next(e for e in self.events.values()
                                if e.idempotency_key == idempotency_key and e.connector == str(connector))
                return existing, False
            self._seen_keys.add(dedup)
        event = WebhookEvent(connector=str(connector), kind=str(kind),
                             payload=dict(payload), idempotency_key=str(idempotency_key))
        self.events[event.id] = event
        return event, True

    def receive_signed(self, connector: str, kind: str, raw_body: bytes,
                       secret: str, signature_hex: str, idempotency_key: str = ""):
        if not verify_signature(secret, raw_body, signature_hex):
            from ..core.errors import PermissionDeniedError
            raise PermissionDeniedError("Webhook signature verification failed")
        payload = json.loads(raw_body.decode("utf-8"))
        return self.receive(connector, kind, payload, idempotency_key)
