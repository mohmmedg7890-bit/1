"""Document retention policy by type. Legal holds always win;
purging is a policy decision that stays auditable, never automatic."""
from __future__ import annotations
from datetime import date

# Indicative defaults — VERIFY against current Saudi/legal requirements
# for the taxpayer's sector before configuring purges (docs/TAX_RULES.md).
RETENTION_YEARS = {
    "tax_invoice": 6,
    "tax_return": 6,
    "journal": 6,
    "bank_statement": 6,
    "contract": 6,
    "guest_record": 2,
    "marketing_consent": 3,
}


def purge_eligible(record_date, doc_type: str, as_of: date, legal_hold: bool = False) -> dict:
    if legal_hold:
        return {"eligible": False, "reason": "legal_hold"}
    years = RETENTION_YEARS.get(str(doc_type))
    if years is None:
        return {"eligible": False, "reason": "unknown_doc_type_needs_verification"}
    if isinstance(record_date, str):
        record_date = date.fromisoformat(record_date)
    age_years = (as_of - record_date).days / 365.25
    return {"eligible": age_years >= years,
            "reason": "retention_satisfied" if age_years >= years else f"within_{years}_year_retention",
            "retention_years": years}
