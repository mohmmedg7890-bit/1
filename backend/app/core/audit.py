"""Append-only, hash-chained audit log (tamper-evident).

Each entry hashes (prev_hash + canonical entry). Editing any past entry
breaks verification from that point onward. The PostgreSQL schema also
blocks UPDATE/DELETE with a trigger (db/schema.postgres.sql)."""
from __future__ import annotations
import hashlib
import json
from dataclasses import dataclass, field

from .ids import new_id
from .time import now_utc

_SECRET_KEYS = ("password", "secret", "token", "authorization", "api_key", "apikey")


def mask_secrets(value):
    """Recursively mask secret-looking keys before anything is logged."""
    if isinstance(value, dict):
        return {k: ("***" if any(s in str(k).lower() for s in _SECRET_KEYS) else mask_secrets(v))
                for k, v in value.items()}
    if isinstance(value, list):
        return [mask_secrets(v) for v in value]
    return value


def _entry_hash(payload: dict) -> str:
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


@dataclass
class AuditEntry:
    action: str
    tenant_id: str = ""
    actor: str = "system"
    entity_type: str = ""
    entity_id: str = ""
    details: dict = field(default_factory=dict)
    entry_id: str = field(default_factory=lambda: new_id("audit"))
    prev_hash: str = ""
    entry_hash: str = ""
    created_at: object = None

    def payload(self) -> dict:
        return {"action": self.action, "tenant_id": self.tenant_id, "actor": self.actor,
                "entity_type": self.entity_type, "entity_id": self.entity_id,
                "details": self.details, "prev_hash": self.prev_hash,
                "entry_id": self.entry_id,
                "created_at": self.created_at.isoformat() if self.created_at else ""}


class AuditLog:
    """Append-only. There is deliberately no update/delete API."""

    def __init__(self):
        self.entries: list[AuditEntry] = []

    def record(self, action: str, tenant_id: str = "", actor: str = "system",
               entity_type: str = "", entity_id: str = "", details: dict | None = None) -> AuditEntry:
        entry = AuditEntry(action=action, tenant_id=str(tenant_id), actor=actor,
                           entity_type=entity_type, entity_id=str(entity_id),
                           details=mask_secrets(details or {}),
                           prev_hash=self.entries[-1].entry_hash if self.entries else "GENESIS",
                           created_at=now_utc())
        entry.entry_hash = _entry_hash(entry.payload())
        self.entries.append(entry)
        return entry

    def verify_chain(self) -> bool:
        prev = "GENESIS"
        for entry in self.entries:
            if entry.prev_hash != prev:
                return False
            if _entry_hash(entry.payload()) != entry.entry_hash:
                return False
            prev = entry.entry_hash
        return True

    def for_tenant(self, tenant_id: str) -> list[AuditEntry]:
        return [e for e in self.entries if e.tenant_id == str(tenant_id)]
