"""Scoped service accounts (machine identities, least privilege)."""
from __future__ import annotations
import hashlib
import secrets
from dataclasses import dataclass, field

from ..core.ids import new_id
from ..core.time import now_utc
from .authorization import Permission, has_permission


@dataclass
class ServiceAccount:
    name: str
    tenant_id: str
    scopes: tuple = ()          # Permission values or "*"
    id: str = field(default_factory=lambda: new_id("svc"))
    token_hash: str = ""
    active: bool = True
    created_at: object = field(default_factory=now_utc)

    def issue_token(self) -> str:
        token = secrets.token_urlsafe(32)
        self.token_hash = hashlib.sha256(token.encode()).hexdigest()
        return token  # shown once; only the hash is stored

    def verify_token(self, token: str) -> bool:
        if not self.active or not token:
            return False
        candidate = hashlib.sha256(token.encode()).hexdigest()
        return secrets.compare_digest(candidate, self.token_hash)

    def allows(self, permission: Permission) -> bool:
        if not self.active:
            return False
        if "*" in self.scopes:
            return True
        return permission.value in self.scopes or has_permission(self.scopes, permission)

    def deactivate(self) -> None:
        self.active = False


def verify_service_token(accounts, token: str, permission: Permission) -> ServiceAccount | None:
    for account in accounts or []:
        if account.verify_token(token) and account.allows(permission):
            return account
    return None
