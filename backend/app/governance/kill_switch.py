"""Kill switches: global and per-tenant/category stop for sensitive actions."""
from __future__ import annotations
from dataclasses import dataclass, field

from ..core.errors import PermissionDeniedError


@dataclass
class KillSwitch:
    global_blocked: bool = False
    blocked_categories: set = field(default_factory=set)
    tenant_blocked: dict = field(default_factory=dict)   # tenant_id -> bool
    _category_map: dict = field(default_factory=dict)

    def register_category(self, action: str, category: str) -> None:
        self._category_map[action] = category

    def category_of(self, action: str) -> str:
        if action in self._category_map:
            return self._category_map[action]
        lowered = str(action).lower()
        for prefix, category in (("tax", "tax"), ("submit", "external"), ("pay", "payments"),
                                 ("post", "accounting"), ("close", "accounting"),
                                 ("browser", "browser"), ("price", "commercial")):
            if prefix in lowered:
                return category
        return action

    def is_blocked(self, action: str, tenant_id: str = "") -> bool:
        if self.global_blocked:
            return True
        if tenant_id and self.tenant_blocked.get(str(tenant_id)):
            return True
        return self.category_of(action) in self.blocked_categories

    def assert_not_blocked(self, action: str, tenant_id: str = "") -> None:
        if self.is_blocked(action, tenant_id):
            raise PermissionDeniedError(f"Kill switch active for: {action}",
                                        f"مفتاح الإيقاف مفعّل لإجراء: {action}")

    def trip(self, category: str | None = None, tenant_id: str = "") -> None:
        if category:
            self.blocked_categories.add(category)
        elif tenant_id:
            self.tenant_blocked[str(tenant_id)] = True
        else:
            self.global_blocked = True

    def reset(self, category: str | None = None, tenant_id: str = "") -> None:
        if category:
            self.blocked_categories.discard(category)
        elif tenant_id:
            self.tenant_blocked[str(tenant_id)] = False
        else:
            self.global_blocked = False
