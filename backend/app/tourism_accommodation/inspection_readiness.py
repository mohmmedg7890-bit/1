"""Inspection readiness: critical violations and missing documents block."""
from __future__ import annotations


def readiness(violations: list[dict], documents: list[dict]) -> dict:
    critical_open = [v for v in violations or []
                     if str(v.get("severity", "")).lower() == "critical" and not v.get("resolved")]
    missing_docs = [d.get("name") for d in documents or [] if not d.get("present")]
    return {"ready": not critical_open and not missing_docs,
            "critical_open": critical_open, "missing_documents": missing_docs}
