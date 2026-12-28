"""Identity route handlers (framework-agnostic)."""
from __future__ import annotations

from .authentication import AuthService
from .models import Role
from .schemas import LoginRequest, RegisterRequest

_service = AuthService()


def _register(ctx, payload):
    req = RegisterRequest(email=payload.get("email", ""), password=payload.get("password", ""),
                          full_name=payload.get("full_name", ""))
    errors = req.validate()
    if errors:
        return {"ok": False, "errors": errors}
    user = _service.register(req.email, req.password, req.full_name)
    return {"ok": True, "user_id": user.id, "email": user.email}


def _login(ctx, payload):
    req = LoginRequest(email=payload.get("email", ""), password=payload.get("password", ""),
                       mfa_code=payload.get("mfa_code", ""))
    errors = req.validate()
    if errors:
        return {"ok": False, "errors": errors}
    session = _service.login(req.email, req.password, req.mfa_code)
    return {"ok": True, "token": session.token, "tenant_id": session.tenant_id, "roles": list(session.roles)}


def _membership(ctx, payload):
    membership = _service.add_membership(payload["user_id"], payload["company_id"],
                                         Role(payload.get("role", "readonly")))
    return {"ok": True, "membership_id": membership.id}


HANDLERS = {"register": _register, "login": _login, "membership": _membership}
