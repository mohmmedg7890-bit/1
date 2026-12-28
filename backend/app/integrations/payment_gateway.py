"""Payment gateway boundary: charges are initiated, never presumed settled."""
from __future__ import annotations
from decimal import Decimal

from ..core.errors import ValidationAppError
from ..core.money import money
from .contracts import ConnectorConfig


class PaymentGateway:
    name = "payment_gateway"
    config = ConnectorConfig(name="payment_gateway", required_env=["PAYMENT_GATEWAY_API_KEY"])

    def __init__(self, transport=None):
        self.transport = transport

    def charge(self, amount, reference: str, idempotency_key: str) -> dict:
        self.config.require_credentials()
        amount = money(amount)
        if amount <= 0:
            raise ValidationAppError("Charge amount must be positive")
        if not idempotency_key:
            raise ValidationAppError("Payment charges require an idempotency key")
        if self.transport is None:
            from ..core.errors import ConfigurationError
            raise ConfigurationError("Payment gateway has no transport configured")
        response = self.transport({"amount": str(amount), "reference": reference,
                                   "idempotency_key": idempotency_key})
        status = str((response or {}).get("status", "")).lower()
        return {"reference": reference, "amount": amount,
                "provider_status": status,
                "settled": status in ("settled", "captured", "succeeded"),
                "provider_ref": str((response or {}).get("id", ""))}
