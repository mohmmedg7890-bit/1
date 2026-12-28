"""hr agent — people operations."""
from .base import BaseAgent


class HrAgent(BaseAgent):
    role = 'hr'
    specialty = 'people operations'
    allowed_tools = ('people.payroll',)
    REQUIRED_FACTS = ('employees',)

    def _assess(self, facts, opinion):
        for missing in opinion.needs_evidence:
            opinion.risks.append('Payroll opinion needs the employee register.' + f" Missing: {missing}.")
        # Deterministic, evidence-bound heuristics only:
        if facts.get("evidence_refs"):
            opinion.recommendations.append("Assess against the attached evidence refs: " + ", ".join(map(str, facts["evidence_refs"])))
        else:
            opinion.risks.append("No evidence refs supplied; conclusions are preliminary.")
        opinion.recommendations.append(f"Use tools {', '.join(self.allowed_tools) or 'none'}; final figures must come from deterministic engines.")
