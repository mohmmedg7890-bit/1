"""Authentication: PBKDF2 password hashing, sessions, token revocation."""
from __future__ import annotations
import hashlib
import hmac
import secrets
from dataclasses import dataclass, field

from ..core.errors import PermissionDeniedError
from ..core.ids import new_id
from ..core.time import now_utc
from .models import User, Role, Membership

_ITERATIONS = 600_000


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, _ITERATIONS)
    return f"pbkdf2_sha256${_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _algo, iters, salt_hex, digest_hex = stored.split("$")
        candidate = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), int(iters))
    except Exception:
        return False
    return hmac.compare_digest(candidate.hex(), digest_hex)


@dataclass
class Session:
    user_id: str
    tenant_id: str
    roles: tuple = ()
    session_id: str = field(default_factory=lambda: new_id("sess"))
    token: str = field(default_factory=lambda: secrets.token_urlsafe(32))
    created_at: object = field(default_factory=now_utc)
    revoked: bool = False


class AuthService:
    def __init__(self):
        self.users_by_email: dict[str, User] = {}
        self.memberships: list[Membership] = []
        self.sessions: dict[str, Session] = {}

    def register(self, email: str, password: str, full_name: str = "") -> User:
        email = (email or "").strip().lower()
        if email in self.users_by_email:
            raise PermissionDeniedError("Email already registered", "البريد مسجل مسبقاً")
        user = User(email=email, full_name=full_name, password_hash=hash_password(password))
        self.users_by_email[email] = user
        return user

    def add_membership(self, user_id: str, company_id: str, role: Role) -> Membership:
        membership = Membership(user_id=user_id, company_id=company_id, role=role)
        self.memberships.append(membership)
        return membership

    def login(self, email: str, password: str, mfa_code: str = "") -> Session:
        user = self.users_by_email.get((email or "").strip().lower())
        if user is None or not user.is_active or not verify_password(password, user.password_hash):
            raise PermissionDeniedError("Invalid credentials", "بيانات الدخول غير صحيحة")
        if user.mfa_enabled:
            from .mfa import verify_totp
            if not verify_totp(user.mfa_secret, mfa_code):
                raise PermissionDeniedError("MFA code required/invalid", "رمز التحقق الإضافي مطلوب أو غير صحيح")
        memberships = [m for m in self.memberships if m.user_id == user.id]
        tenant_id = memberships[0].tenant_id if memberships else ""
        roles = tuple(m.role.value for m in memberships)
        session = Session(user_id=user.id, tenant_id=tenant_id, roles=roles)
        self.sessions[session.token] = session
        return session

    def authenticate(self, token: str) -> Session:
        session = self.sessions.get(token or "")
        if session is None or session.revoked:
            raise PermissionDeniedError("Invalid or revoked session", "جلسة غير صالحة أو ملغاة")
        return session

    def revoke(self, token: str) -> None:
        session = self.sessions.get(token or "")
        if session:
            session.revoked = True

    def revoke_all_for_user(self, user_id: str) -> int:
        count = 0
        for session in self.sessions.values():
            if session.user_id == user_id and not session.revoked:
                session.revoked = True
                count += 1
        return count
