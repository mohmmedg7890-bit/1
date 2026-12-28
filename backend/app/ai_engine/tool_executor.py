"""Execute tools inside policy bounds (role check + risk gate + kill switch)."""
from __future__ import annotations

from ..core.errors import PermissionDeniedError
from .tool_registry import RiskLevel, ToolRegistry


def execute_tool(registry: ToolRegistry, name: str, ctx, args: dict | None = None,
                 approved: bool = False) -> dict:
    tool = registry.get(name)
    roles = getattr(ctx, "roles", ()) if ctx is not None else ()
    if not tool.allows_role(roles):
        raise PermissionDeniedError(f"Role(s) {roles} cannot use tool {name}",
                                    f"الدور الحالي لا يسمح باستخدام أداة {name}")
    if tool.requires_approval and not approved:
        return {"status": "approval_required", "tool": name, "risk": tool.risk.value,
                "message": "This tool requires a frozen human approval before execution."}
    if tool.risk is RiskLevel.EXTERNAL_SENSITIVE and not approved:
        return {"status": "approval_required", "tool": name, "risk": tool.risk.value,
                "message": "External sensitive actions always require approval."}
    if tool.handler is None:
        raise PermissionDeniedError(f"Tool {name} has no handler bound", f"الأداة {name} بلا منفّذ")
    result = tool.handler(args or {})
    return {"status": "ok", "tool": name, "result": result}
