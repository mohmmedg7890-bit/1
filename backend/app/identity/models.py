"""Users, organisations (companies), memberships and roles."""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum

from ..core.ids import new_id
from ..core.time import now_utc


class Role(str, Enum):
    OWNER = "owner"
    ADMIN = "admin"
    FINANCE_MANAGER = "finance_manager"
    ACCOUNTANT = "accountant"
    AUDITOR = "auditor"
    HOTEL_MANAGER = "hotel_manager"
    FRONT_DESK = "front_desk"
    HOUSEKEEPING = "housekeeping"
    READONLY = "readonly"
    SERVICE = "service"


@dataclass
class Organization:
    """A legal entity (المؤسسة القانونية) — distinct from taxpayer/establishment."""
    name: str
    tenant_id: str = field(default_factory=lambda: new_id("org"))
    id: str = field(default_factory=lambda: new_id("org"))


@dataclass
class User:
    email: str
    full_name: str = ""
    id: str = field(default_factory=lambda: new_id("user"))
    password_hash: str = ""
    is_active: bool = True
    mfa_enabled: bool = False
    mfa_secret: str = ""
    created_at: object = field(default_factory=now_utc)


@dataclass
class Membership:
    user_id: str
    company_id: str
    role: Role
    tenant_id: str = ""
    id: str = field(default_factory=lambda: new_id("mem"))

    def __post_init__(self):
        if not self.tenant_id:
            self.tenant_id = self.company_id
