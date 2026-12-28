"""Delegation/consent grants with expiry and revocation."""
from __future__ import annotations
from dataclasses import dataclass, field

from ..core.ids import new_id
from ..core.time import now_utc


@dataclass
class ConsentGrant:
    tenant_id: str
    grantor: str
    grantee: str
    scope: str                     # e.g. "tax.prepare", "hotel.read"
    expires_at: object = None      # datetime or None
    id: str = field(default_factory=lambda: new_id("consent"))
    revoked_at: object = None

    def is_active(self, at=None) -> bool:
        at = at or now_utc()
        if self.revoked_at is not None:
            return False
        return self.expires_at is None or at < self.expires_at

    def revoke(self) -> None:
        self.revoked_at = now_utc()

    def allows(self, scope: str, at=None) -> bool:
        return self.is_active(at) and (self.scope == scope or self.scope == "*")


class ConsentRegistry:
    def __init__(self):
        self.grants: list[ConsentGrant] = []

    def grant(self, tenant_id, grantor, grantee, scope, expires_at=None) -> ConsentGrant:
        item = ConsentGrant(tenant_id=str(tenant_id), grantor=grantor, grantee=grantee,
                            scope=scope, expires_at=expires_at)
        self.grants.append(item)
        return item

    def can(self, tenant_id: str, grantee: str, scope: str, at=None) -> bool:
        return any(g.tenant_id == str(tenant_id) and g.grantee == grantee and g.allows(scope, at)
                   for g in self.grants)
