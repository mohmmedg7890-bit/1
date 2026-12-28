"""Import/export evidence and zero-rating readiness."""
from __future__ import annotations
from dataclasses import dataclass, field


@dataclass
class CustomsEvidence:
    document_type: str        # customs_declaration|export_proof|import_declaration
    reference: str = ""
    present: bool = False


def export_readiness(evidences: list[CustomsEvidence]) -> dict:
    needed = {"customs_declaration", "export_proof"}
    present = {e.document_type for e in evidences or [] if e.present and e.reference}
    missing = sorted(needed - present)
    return {"zero_rating_supported": not missing, "missing": missing,
            "message": ("Export evidence complete." if not missing
                        else f"Missing export evidence: {missing} — do not zero-rate yet.")}


def import_readiness(evidences: list[CustomsEvidence]) -> dict:
    present = {e.document_type for e in evidences or [] if e.present and e.reference}
    missing = sorted({"import_declaration"} - present)
    return {"import_vat_documented": not missing, "missing": missing,
            "message": ("Import declaration present." if not missing
                        else "Import declaration missing; input VAT at import needs documentation.")}
