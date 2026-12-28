"""SMS sender boundary (provider via env credentials)."""
from __future__ import annotations

from ..core.errors import ValidationAppError
from .contracts import ConnectorConfig


class SmsSender:
    name = "sms"
    config = ConnectorConfig(name="sms", required_env=["SMS_API_KEY"])

    def __init__(self, transport=None):
        self.transport = transport

    def send(self, to_ref: str, body: str) -> dict:
        self.config.require_credentials()
        if not str(body or "").strip():
            raise ValidationAppError("SMS body cannot be empty")
        if self.transport is None:
            from ..core.errors import ConfigurationError
            raise ConfigurationError("SMS connector has no transport configured")
        response = self.transport({"to": to_ref, "body": body})
        return {"sent": bool((response or {}).get("ok")), "channel": "sms",
                "provider_ref": str((response or {}).get("id", ""))}
