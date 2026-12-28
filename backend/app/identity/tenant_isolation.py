"""Multi-tenant isolation helpers (RLS companion for PostgreSQL)."""
from __future__ import annotations

from ..core.errors import PermissionDeniedError
from ..core.tenant_context import TenantContext, require_tenant_context


def scope_filter(ctx: TenantContext | None = None) -> dict:
    """Standard tenant predicate every query/export/job must apply."""
    ctx = ctx or require_tenant_context()
    return {"tenant_id": str(ctx.tenant_id)}


def assert_record_tenant(record, ctx: TenantContext | None = None) -> None:
    ctx = ctx or require_tenant_context()
    tenant = getattr(record, "tenant_id", None) or (
        record.get("tenant_id") if isinstance(record, dict) else None)
    if tenant is not None and str(tenant) != str(ctx.tenant_id):
        raise PermissionDeniedError("Cross-tenant record access denied",
                                    "تم رفض الوصول لسجل منشأة أخرى")


def assert_export_scope(records, ctx: TenantContext | None = None) -> int:
    """Exports are the classic silent leak path — verify every row's tenant."""
    for record in records or []:
        assert_record_tenant(record, ctx)
    return len(records or [])


def rls_policy_sql() -> str:
    """Reference RLS policy (PostgreSQL): enable on tenant-owned tables
    created by migration 002; the app sets app.tenant_id per transaction
    via core.database.apply_tenant_rls."""
    return (
        "CREATE POLICY tenant_isolation ON {table} "
        "USING (tenant_id = current_setting('app.tenant_id', true)) "
        "WITH CHECK (tenant_id = current_setting('app.tenant_id', true))"
    )
