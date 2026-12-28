"""compliance agent — regulatory watch and licensing."""
from .base import BaseAgent


class ComplianceAgent(BaseAgent):
    role = 'compliance'
    specialty = 'regulatory watch and licensing'
    allowed_tools = ('knowledge.sources',)
    REQUIRED_FACTS = ('licenses',)

    def _assess(self, facts, opinion):
        for missing in opinion.needs_evidence:
            opinion.risks.append('Compliance needs the license register with expiries.' + f" Missing: {missing}.")
        # Deterministic, evidence-bound heuristics only:
        if facts.get("evidence_refs"):
            opinion.recommendations.append("Assess against the attached evidence refs: " + ", ".join(map(str, facts["evidence_refs"])))
        else:
            opinion.risks.append("No evidence refs supplied; conclusions are preliminary.")
        opinion.recommendations.append(f"Use tools {', '.join(self.allowed_tools) or 'none'}; final figures must come from deterministic engines.")
