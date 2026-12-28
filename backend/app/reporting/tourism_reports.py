"""Tourism reports — template-verified shapes only for official use."""
from __future__ import annotations

from ..core.money import money
from ..tourism_accommodation.regulatory_reports import build_monitoring_report


def tourism_report(records: list, template_version: str = "", template_verified: bool = False) -> dict:
    payload = build_monitoring_report(records, template_version, template_verified)
    return {"kind": "tourism_monitoring", **payload}
