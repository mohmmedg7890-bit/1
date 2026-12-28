"""investment agent — feasibility and capital allocation."""
from .base import BaseAgent


class InvestmentAgent(BaseAgent):
    role = 'investment'
    specialty = 'feasibility and capital allocation'
    allowed_tools = ('investment.feasibility',)
    REQUIRED_FACTS = ('cashflows', 'discount_rate')

    def _assess(self, facts, opinion):
        for missing in opinion.needs_evidence:
            opinion.risks.append('Feasibility needs cashflows and a discount rate.' + f" Missing: {missing}.")
        # Deterministic, evidence-bound heuristics only:
        if facts.get("evidence_refs"):
            opinion.recommendations.append("Assess against the attached evidence refs: " + ", ".join(map(str, facts["evidence_refs"])))
        else:
            opinion.risks.append("No evidence refs supplied; conclusions are preliminary.")
        opinion.recommendations.append(f"Use tools {', '.join(self.allowed_tools) or 'none'}; final figures must come from deterministic engines.")
