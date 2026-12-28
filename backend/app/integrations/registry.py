"""Connector registry with per-tenant enablement."""
from __future__ import annotations

from ..core.errors import NotFoundError
from .contracts import ConnectorConfig


class ConnectorRegistry:
    def __init__(self):
        self.configs: dict[str, ConnectorConfig] = {}
        self.enabled_by_tenant: dict[tuple[str, str], bool] = {}

    def register(self, config: ConnectorConfig) -> ConnectorConfig:
        self.configs[config.name] = config
        return config

    def set_enabled(self, tenant_id: str, name: str, enabled: bool) -> None:
        self.enabled_by_tenant[(str(tenant_id), name)] = bool(enabled)

    def is_enabled(self, tenant_id: str, name: str) -> bool:
        if (str(tenant_id), name) in self.enabled_by_tenant:
            return self.enabled_by_tenant[(str(tenant_id), name)]
        config = self.configs.get(name)
        return bool(config and config.enabled)

    def get(self, name: str) -> ConnectorConfig:
        config = self.configs.get(name)
        if config is None:
            raise NotFoundError(f"Connector not registered: {name}")
        return config
