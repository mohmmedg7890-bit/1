"""Integrations route handlers."""
from __future__ import annotations

from .connector_health import ConnectorHealth
from .registry import ConnectorRegistry

_registry = ConnectorRegistry()
_health = ConnectorHealth()


def _health(ctx, payload):
    names = [c["name"] for c in payload.get("connectors", [])] or list(_registry.configs)
    return {"ok": True, "health": _health.report(str(payload.get("tenant_id", "")), names)}


def _list(ctx, payload):
    return {"ok": True, "connectors": [{"name": c.name, "required_env": list(c.required_env),
                                        "enabled": c.enabled}
                                       for c in _registry.configs.values()]}


HANDLERS = {"health": _health, "list_connectors": _list}
