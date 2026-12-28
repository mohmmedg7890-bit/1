"""WhatsApp messaging boundary (template messages via configured provider)."""
from __future__ import annotations

from ..core.errors import ValidationAppError
from .contracts import ConnectorConfig


class WhatsAppSender:
    name = "whatsapp"
    config = ConnectorConfig(name="whatsapp", required_env=["WHATSAPP_API_TOKEN"])

    def __init__(self, transport=None):
        self.transport = transport

    def send_template(self, to_ref: str, template: str, params: dict | None = None) -> dict:
        self.config.require_credentials()
        if not template:
            raise ValidationAppError("WhatsApp requires an approved template name")
        if self.transport is None:
            from ..core.errors import ConfigurationError
            raise ConfigurationError("WhatsApp connector has no transport configured")
        response = self.transport({"to": to_ref, "template": template, "params": params or {}})
        return {"sent": bool((response or {}).get("ok")), "channel": "whatsapp",
                "provider_ref": str((response or {}).get("id", ""))}
