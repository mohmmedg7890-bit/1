"""tourism agent — tourism accommodation and monitoring."""
from .base import BaseAgent


class TourismAgent(BaseAgent):
    role = 'tourism'
    specialty = 'tourism accommodation and monitoring'
    allowed_tools = ('tourism.reconcile',)
    REQUIRED_FACTS = ('accommodation_records', 'facility')

    def _assess(self, facts, opinion):
        for missing in opinion.needs_evidence:
            opinion.risks.append('Tourism reporting needs records and the facility scope.' + f" Missing: {missing}.")
        # Deterministic, evidence-bound heuristics only:
        if facts.get("evidence_refs"):
            opinion.recommendations.append("Assess against the attached evidence refs: " + ", ".join(map(str, facts["evidence_refs"])))
        else:
            opinion.risks.append("No evidence refs supplied; conclusions are preliminary.")
        opinion.recommendations.append(f"Use tools {', '.join(self.allowed_tools) or 'none'}; final figures must come from deterministic engines.")
