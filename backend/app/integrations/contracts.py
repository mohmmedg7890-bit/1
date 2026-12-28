"""Connector contracts.

Every connector must:
- read credentials from the environment (never from payloads or DB rows),
- be idempotent (re-importing the same external records changes nothing),
- fail loudly when unconfigured (never silently return empty success).
"""
from __future__ import annotations
import os
from dataclasses import dataclass, field
from typing import Protocol

from ..core.errors import ConfigurationError


@dataclass
class ConnectorConfig:
    name: str
    required_env: list = field(default_factory=list)
    enabled: bool = True

    def require_credentials(self) -> dict:
        missing = [k for k in self.required_env if not os.environ.get(k)]
        if missing:
            raise ConfigurationError(
                f"Connector {self.name} is not configured; missing env: {', '.join(missing)}")
        return {k: os.environ[k] for k in self.required_env}


@dataclass
class SyncResult:
    connector: str
    fetched: int = 0
    imported: int = 0
    duplicates: int = 0
    findings: list = field(default_factory=list)


class BookingSource(Protocol):
    """Channels expose reservations in a common shape."""
    def list_reservations(self, since: str = "") -> list[dict]: ...


def dedup_by_external_id(records: list[dict], seen: set) -> tuple[list[dict], int]:
    fresh, dupes = [], 0
    for record in records or []:
        ext_id = str(record.get("external_id") or record.get("id") or "")
        if ext_id and ext_id in seen:
            dupes += 1
            continue
        if ext_id:
            seen.add(ext_id)
        fresh.append(record)
    return fresh, dupes
