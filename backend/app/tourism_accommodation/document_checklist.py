"""Document checklists by facility category (templates, verify per authority)."""
from __future__ import annotations

_COMMON = ["facility_licence", "classification_certificate", "safety_documents"]
_BY_CATEGORY = {
    "hotel": _COMMON + ["fire_safety", "food_handling_permits"],
    "serviced_apartments": _COMMON + ["building_safety"],
    "chalet": _COMMON + ["site_safety"],
    "furnished_units": _COMMON,
}


def checklist_for(category: str) -> list[str]:
    return list(_BY_CATEGORY.get(str(category or ""), _COMMON))


def missing_documents(category: str, present: list[str]) -> list[str]:
    present_set = set(present or [])
    return [d for d in checklist_for(category) if d not in present_set]
