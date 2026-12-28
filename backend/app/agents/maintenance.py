"""maintenance agent — maintenance and quality."""
from .base import BaseAgent


class MaintenanceAgent(BaseAgent):
    role = 'maintenance'
    specialty = 'maintenance and quality'
    allowed_tools = ('hotel.maintenance',)
    REQUIRED_FACTS = ('maintenance_requests',)

    def _assess(self, facts, opinion):
        for missing in opinion.needs_evidence:
            opinion.risks.append('Maintenance view needs open requests.' + f" Missing: {missing}.")
        # Deterministic, evidence-bound heuristics only:
        if facts.get("evidence_refs"):
            opinion.recommendations.append("Assess against the attached evidence refs: " + ", ".join(map(str, facts["evidence_refs"])))
        else:
            opinion.risks.append("No evidence refs supplied; conclusions are preliminary.")
        opinion.recommendations.append(f"Use tools {', '.join(self.allowed_tools) or 'none'}; final figures must come from deterministic engines.")
