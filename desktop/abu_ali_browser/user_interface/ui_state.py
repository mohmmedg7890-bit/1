"""UI state aggregation (pure functions over registries)."""
from __future__ import annotations


def build_ui_state(tabs: list, sessions: list, audit_entries: list | None = None) -> dict:
    return {
        "tabs_open": sum(1 for t in tabs if getattr(t, "status", "") == "open"),
        "tabs_total": len(tabs),
        "sessions_active": sum(1 for s in sessions if getattr(s, "status", "") == "active"),
        "sessions_total": len(sessions),
        "tabs": [t.to_dict() if hasattr(t, "to_dict") else dict(t) for t in tabs],
        "sessions": [s.to_dict() if hasattr(s, "to_dict") else dict(s) for s in sessions],
        "recent_audit": list(audit_entries or [])[-10:],
    }
