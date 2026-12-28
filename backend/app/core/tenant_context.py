"""Tenant context (company + establishment + actor) carried per request/job.

Every repository query must go through this context — direct cross-tenant
access raises instead of leaking (spec rule 2)."""
from __future__ import annotations
import contextvars
from dataclasses import dataclass, field

from .errors import PermissionDeniedError


@dataclass(frozen=True)
class TenantContext:
    company_id: str
    establishment_id: str = ""
    user_id: str = ""
    roles: tuple[str, ...] = ()
    tenant_id: str = ""   # defaults to company_id when empty

    def __post_init__(self):
        if not self.tenant_id:
            object.__setattr__(self, "tenant_id", self.company_id)
        if not self.company_id:
            raise ValueError("TenantContext requires company_id")

    def has_role(self, role: str) -> bool:
        return role in self.roles or "admin" in self.roles


_current: contextvars.ContextVar[TenantContext | None] = contextvars.ContextVar(
    "abu_ali_tenant_context", default=None)


def set_tenant_context(ctx: TenantContext):
    return _current.set(ctx)


def get_tenant_context() -> TenantContext | None:
    return _current.get()


def require_tenant_context() -> TenantContext:
    ctx = _current.get()
    if ctx is None:
        raise PermissionDeniedError("Tenant context is required for this operation",
                                    "سياق المنشأة مطلوب لتنفيذ هذه العملية")
    return ctx


def reset_tenant_context(token) -> None:
    _current.reset(token)


def run_with_tenant(ctx: TenantContext, fn, *args, **kwargs):
    token = set_tenant_context(ctx)
    try:
        return fn(*args, **kwargs)
    finally:
        reset_tenant_context(token)


def assert_same_tenant(record_tenant_id: str, ctx: TenantContext | None = None) -> None:
    ctx = ctx or require_tenant_context()
    if str(record_tenant_id) != str(ctx.tenant_id):
        raise PermissionDeniedError("Cross-tenant access denied",
                                    "تم رفض الوصول عبر المنشآت (عزل بيانات)")
