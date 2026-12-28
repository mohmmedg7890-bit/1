"""Identity request/response contracts (framework-free validation)."""
from __future__ import annotations
import re
from dataclasses import dataclass

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@dataclass
class RegisterRequest:
    email: str
    password: str
    full_name: str = ""

    def validate(self) -> list[str]:
        errors = []
        if not _EMAIL.match(self.email or ""):
            errors.append("email format invalid")
        if len(self.password or "") < 10:
            errors.append("password must be at least 10 characters")
        return errors


@dataclass
class LoginRequest:
    email: str
    password: str
    mfa_code: str = ""

    def validate(self) -> list[str]:
        errors = []
        if not self.email:
            errors.append("email required")
        if not self.password:
            errors.append("password required")
        return errors


@dataclass
class InviteRequest:
    email: str
    role: str
    company_id: str

    def validate(self) -> list[str]:
        errors = []
        if not _EMAIL.match(self.email or ""):
            errors.append("email format invalid")
        if not self.role:
            errors.append("role required")
        if not self.company_id:
            errors.append("company_id required")
        return errors
