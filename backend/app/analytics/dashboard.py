"""Dashboard assembly from computed metrics only (gaps stay visible)."""
from __future__ import annotations


def build_dashboard(title: str, cards: list[dict]) -> dict:
    """cards: {name, value, unit, status(ok|warning|missing)}"""
    visible = []
    for card in cards or []:
        value = card.get("value")
        visible.append({"name": card.get("name"), "value": value,
                        "unit": card.get("unit", ""),
                        "status": card.get("status") or ("missing" if value is None else "ok")})
    return {"title": title, "cards": visible,
            "gaps": [c["name"] for c in visible if c["status"] == "missing"]}
