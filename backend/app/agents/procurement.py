"""procurement agent — purchasing and inventory."""
from .base import BaseAgent


class ProcurementAgent(BaseAgent):
    role = 'procurement'
    specialty = 'purchasing and inventory'
    allowed_tools = ('procurement.three_way_match',)
    REQUIRED_FACTS = ('purchase_orders', 'goods_receipts')

    def _assess(self, facts, opinion):
        for missing in opinion.needs_evidence:
            opinion.risks.append('Three-way match needs POs and receipts.' + f" Missing: {missing}.")
        # Deterministic, evidence-bound heuristics only:
        if facts.get("evidence_refs"):
            opinion.recommendations.append("Assess against the attached evidence refs: " + ", ".join(map(str, facts["evidence_refs"])))
        else:
            opinion.risks.append("No evidence refs supplied; conclusions are preliminary.")
        opinion.recommendations.append(f"Use tools {', '.join(self.allowed_tools) or 'none'}; final figures must come from deterministic engines.")
