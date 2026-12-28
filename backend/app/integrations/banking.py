"""Banking connector: statement import with idempotent lines (env-only creds)."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import money
from .contracts import ConnectorConfig, SyncResult


class BankingConnector:
    name = "banking"
    config = ConnectorConfig(name="banking", required_env=["BANKING_API_KEY"])

    def __init__(self, transport=None):
        self.transport = transport

    def fetch_statement_lines(self, since: str = "") -> list[dict]:
        self.config.require_credentials()
        if self.transport is None:
            from ..core.errors import ConfigurationError
            raise ConfigurationError("Banking connector has no transport configured")
        raw = self.transport({"since": since})
        lines = []
        for item in raw or []:
            lines.append({
                "external_id": str(item.get("id") or item.get("reference") or ""),
                "date": item.get("date") or item.get("booking_date") or "",
                "description": item.get("description") or item.get("narrative") or "",
                "amount": money(item.get("amount", 0)),
            })
        return lines

    def sync(self, seen_external_ids: set, since: str = "") -> SyncResult:
        lines = self.fetch_statement_lines(since)
        fresh = 0
        for line in lines:
            if line["external_id"] and line["external_id"] in seen_external_ids:
                continue
            if line["external_id"]:
                seen_external_ids.add(line["external_id"])
            fresh += 1
        return SyncResult(connector=self.name, fetched=len(lines), imported=fresh,
                          duplicates=len(lines) - fresh)
