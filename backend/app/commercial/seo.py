"""SEO recommendations as an auditable checklist (no ranking promises)."""
from __future__ import annotations

_CHECKS = ["title_tags_unique", "meta_descriptions_present", "structured_data_reviews",
           "mobile_pagespeed_ok", "arabic_english_content_parity", "booking_engine_linked"]


def checklist(present: list[str]) -> dict:
    present_set = set(present or [])
    missing = [c for c in _CHECKS if c not in present_set]
    return {"present": [c for c in _CHECKS if c in present_set], "missing": missing,
            "score": round((len(_CHECKS) - len(missing)) / len(_CHECKS), 4) if _CHECKS else 0}
