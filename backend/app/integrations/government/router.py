"""Government integrations route handlers."""
from __future__ import annotations

from .capability_registry import CapabilityRegistry

_registry = CapabilityRegistry()


def _capabilities(ctx, payload):
    rows = []
    for cap in _registry.capabilities.values():
        rows.append({"domain": cap.domain, "channel_verified": cap.channel_verified,
                     "mode": _registry.mode_for(cap.domain), "official_ref": cap.official_ref})
    return {"ok": True, "capabilities": rows}


HANDLERS = {"capabilities": _capabilities}
