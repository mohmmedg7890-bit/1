"""Tool registry: named deterministic tools with role + risk contracts."""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum


class RiskLevel(str, Enum):
    READ = "read"
    WRITE_INTERNAL = "write_internal"
    EXTERNAL_SENSITIVE = "external_sensitive"


@dataclass
class Tool:
    name: str
    description: str = ""
    handler: object = None
    allowed_roles: tuple = ("admin", "owner")
    risk: RiskLevel = RiskLevel.READ
    requires_approval: bool = False
    idempotent: bool = True

    def allows_role(self, roles) -> bool:
        return "*" in self.allowed_roles or any(r in self.allowed_roles for r in (roles or ()))


@dataclass
class ToolRegistry:
    tools: dict = field(default_factory=dict)

    def register(self, tool: Tool) -> Tool:
        self.tools[tool.name] = tool
        return tool

    def get(self, name: str) -> Tool:
        tool = self.tools.get(name)
        if tool is None:
            from ..core.errors import NotFoundError
            raise NotFoundError(f"Tool not registered: {name}")
        return tool

    def list_for_roles(self, roles) -> list[dict]:
        return [{"name": t.name, "description": t.description, "risk": t.risk.value,
                 "requires_approval": t.requires_approval}
                for t in self.tools.values() if t.allows_role(roles)]
