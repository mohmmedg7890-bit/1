"""Supply classification incl. out-of-scope, with evidence needs."""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum


class SupplyClassification(str, Enum):
    TAXABLE = "taxable"
    ZERO_RATED = "zero_rated"
    EXEMPT = "exempt"
    OUT_OF_SCOPE = "out_of_scope"


@dataclass
class ClassificationResult:
    classification: SupplyClassification
    needs_evidence: list = field(default_factory=list)
    rationale: str = ""


# category -> (classification, required evidence)
_CATEGORY_RULES = {
    "export_goods": (SupplyClassification.ZERO_RATED, ["customs_declaration", "export_proof"]),
    "international_transport": (SupplyClassification.ZERO_RATED, ["transport_document"]),
    "residential_rent": (SupplyClassification.EXEMPT, []),
    "financial_service": (SupplyClassification.EXEMPT, []),
    "insurance_service": (SupplyClassification.EXEMPT, []),
    "standard_sale": (SupplyClassification.TAXABLE, []),
    "standard_purchase": (SupplyClassification.TAXABLE, []),
    "outside_scope_activity": (SupplyClassification.OUT_OF_SCOPE, []),
}


def classify_supply(category: str, evidence_provided: list[str] | None = None) -> ClassificationResult:
    evidence = set(evidence_provided or [])
    rule = _CATEGORY_RULES.get(str(category or ""))
    if rule is None:
        return ClassificationResult(
            SupplyClassification.TAXABLE,
            needs_evidence=["category_mapping_confirmation"],
            rationale=f"Unmapped category {category!r}; defaulted to taxable pending an approved rule mapping.")
    classification, required = rule
    missing = [e for e in required if e not in evidence]
    rationale = f"Category {category} -> {classification.value}."
    if missing:
        rationale += f" Missing evidence {missing}: zero-rating/exemption must not be assumed until supplied."
    return ClassificationResult(classification, needs_evidence=missing, rationale=rationale)
