"""real_estate agent — property and lease management."""
from .base import BaseAgent


class RealEstateAgent(BaseAgent):
    role = 'real_estate'
    specialty = 'property and lease management'
    allowed_tools = ('property.portfolio',)
    REQUIRED_FACTS = ('leases',)

    def _assess(self, facts, opinion):
        for missing in opinion.needs_evidence:
            opinion.risks.append('Portfolio view needs the lease register.' + f" Missing: {missing}.")
        # Deterministic, evidence-bound heuristics only:
        if facts.get("evidence_refs"):
            opinion.recommendations.append("Assess against the attached evidence refs: " + ", ".join(map(str, facts["evidence_refs"])))
        else:
            opinion.risks.append("No evidence refs supplied; conclusions are preliminary.")
        opinion.recommendations.append(f"Use tools {', '.join(self.allowed_tools) or 'none'}; final figures must come from deterministic engines.")
