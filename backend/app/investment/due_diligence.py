"""Due-diligence checklist completeness."""
from __future__ import annotations

_REQUIRED = ["financial_statements", "legal_documents", "tax_clearance",
             "asset_register", "contracts_major", "management_accounts"]


def checklist(provided: list[str]) -> dict:
    provided_set = set(provided or [])
    missing = [item for item in _REQUIRED if item not in provided_set]
    return {"required": _REQUIRED, "missing": missing, "complete": not missing}
