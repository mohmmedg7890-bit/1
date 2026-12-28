"""executive agent — cross-business coordination."""
from .base import BaseAgent


class ExecutiveAgent(BaseAgent):
    role = 'executive'
    specialty = 'cross-business coordination'
    allowed_tools = ('report.executive',)
    REQUIRED_FACTS = ('period', 'business_units')

    def _assess(self, facts, opinion):
        for missing in opinion.needs_evidence:
            opinion.risks.append('No management view without period and unit scope.' + f" Missing: {missing}.")
        # Deterministic, evidence-bound heuristics only:
        if facts.get("evidence_refs"):
            opinion.recommendations.append("Assess against the attached evidence refs: " + ", ".join(map(str, facts["evidence_refs"])))
        else:
            opinion.risks.append("No evidence refs supplied; conclusions are preliminary.")
        opinion.recommendations.append(f"Use tools {', '.join(self.allowed_tools) or 'none'}; final figures must come from deterministic engines.")
