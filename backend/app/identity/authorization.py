"""RBAC authorisation with tenant/resource constraints."""
from __future__ import annotations
from enum import Enum

from ..core.errors import PermissionDeniedError
from ..core.tenant_context import TenantContext, require_tenant_context
from .models import Role


class Permission(str, Enum):
    READ = "read"
    WRITE = "write"
    POST_JOURNAL = "post_journal"
    CLOSE_PERIOD = "close_period"
    TAX_PREPARE = "tax_prepare"
    TAX_APPROVE = "tax_approve"
    TAX_FILE_MANUAL = "tax_file_manual"
    APPROVE_SENSITIVE = "approve_sensitive"
    MANAGE_USERS = "manage_users"
    MANAGE_HOTEL = "manage_hotel"
    VIEW_AUDIT = "view_audit"
    EXPORT_DATA = "export_data"


ROLE_PERMISSIONS: dict[Role, set[Permission]] = {
    Role.OWNER: set(Permission),
    Role.ADMIN: set(Permission),
    Role.FINANCE_MANAGER: {Permission.READ, Permission.WRITE, Permission.POST_JOURNAL,
                           Permission.CLOSE_PERIOD, Permission.TAX_PREPARE, Permission.TAX_APPROVE,
                           Permission.TAX_FILE_MANUAL, Permission.APPROVE_SENSITIVE,
                           Permission.VIEW_AUDIT, Permission.EXPORT_DATA},
    Role.ACCOUNTANT: {Permission.READ, Permission.WRITE, Permission.POST_JOURNAL, Permission.TAX_PREPARE},
    Role.AUDITOR: {Permission.READ, Permission.VIEW_AUDIT, Permission.EXPORT_DATA},
    Role.HOTEL_MANAGER: {Permission.READ, Permission.WRITE, Permission.MANAGE_HOTEL, Permission.EXPORT_DATA},
    Role.FRONT_DESK: {Permission.READ, Permission.WRITE, Permission.MANAGE_HOTEL},
    Role.HOUSEKEEPING: {Permission.READ, Permission.WRITE},
    Role.READONLY: {Permission.READ},
    Role.SERVICE: {Permission.READ, Permission.WRITE},
}


def has_permission(roles, permission: Permission) -> bool:
    for role in roles or ():
        try:
            parsed = Role(str(role))
        except ValueError:
            continue
        if permission in ROLE_PERMISSIONS.get(parsed, set()):
            return True
    return False


def require_permission(permission: Permission, ctx: TenantContext | None = None) -> None:
    ctx = ctx or require_tenant_context()
    if not has_permission(ctx.roles, permission):
        raise PermissionDeniedError(f"Missing permission: {permission.value}",
                                    f"صلاحية غير كافية: {permission.value}")


def require_approver_distinct(requester_id: str, approver_id: str) -> None:
    """Maker-checker: the preparer can never approve their own sensitive action."""
    if str(requester_id) == str(approver_id):
        raise PermissionDeniedError("Preparer cannot approve own action (maker-checker)",
                                    "لا يجوز للمُعدّ اعتماد عمله")
