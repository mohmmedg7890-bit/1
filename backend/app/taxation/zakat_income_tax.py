"""Zakat / income-tax preparation packs.

Preparation only: completeness of inputs per taxpayer type. Calculations
need the taxpayer's verified rule set in rules_registry — otherwise the
pack reports \u00abيحتاج تحققاً\u00bb instead of assuming bases or rates."""
from __future__ import annotations
from dataclasses import dataclass, field

_PACKS = {
    "company": ["financial_statements", "share_capital", "reserves", "fixed_assets_register",
                "zakat_base_components", "income_tax_adjustments"],
    "individual": ["income_sources", "expenses_evidence", "declarations"],
    "establishment": ["financial_statements", "owner_drawings", "zakat_base_components"],
}


@dataclass
class PrepPack:
    taxpayer_type: str
    provided: list = field(default_factory=list)

    def completeness(self) -> dict:
        required = _PACKS.get(str(self.taxpayer_type), [])
        provided = set(self.provided or [])
        missing = [r for r in required if r not in provided]
        return {"taxpayer_type": self.taxpayer_type, "required": required,
                "missing": missing, "ready_for_calculation": not missing and bool(required),
                "status": "ready" if not missing and required else "needs_verification",
                "message": ("Inputs complete; apply only approved rules from the registry."
                            if not missing and required else
                            f"Missing inputs or unknown taxpayer type — status: يحتاج تحققاً. Missing: {missing}")}
