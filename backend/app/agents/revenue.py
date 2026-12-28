"""revenue agent — pricing and demand."""
from .base import BaseAgent


class RevenueAgent(BaseAgent):
    role = 'revenue'
    specialty = 'pricing and demand'
    allowed_tools = ('commercial.pricing', 'commercial.forecast')
    REQUIRED_FACTS = ('occupancy_history', 'rates')

    def _assess(self, facts, opinion):
        for missing in opinion.needs_evidence:
            opinion.risks.append('Pricing needs occupancy history and current rates.' + f" Missing: {missing}.")
        # Deterministic, evidence-bound heuristics only:
        if facts.get("evidence_refs"):
            opinion.recommendations.append("Assess against the attached evidence refs: " + ", ".join(map(str, facts["evidence_refs"])))
        else:
            opinion.risks.append("No evidence refs supplied; conclusions are preliminary.")
        opinion.recommendations.append(f"Use tools {', '.join(self.allowed_tools) or 'none'}; final figures must come from deterministic engines.")
