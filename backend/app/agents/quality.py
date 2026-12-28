"""quality agent — output review; blocks unverified results."""
from .base import BaseAgent


class QualityAgent(BaseAgent):
    role = 'quality'
    specialty = 'output review; blocks unverified results'
    allowed_tools = ('quality.verify',)
    REQUIRED_FACTS = ('claims', 'evidence_refs')

    def _assess(self, facts, opinion):
        for missing in opinion.needs_evidence:
            opinion.risks.append('Quality gate needs claims and their evidence.' + f" Missing: {missing}.")
        # Deterministic, evidence-bound heuristics only:
        if facts.get("evidence_refs"):
            opinion.recommendations.append("Assess against the attached evidence refs: " + ", ".join(map(str, facts["evidence_refs"])))
        else:
            opinion.risks.append("No evidence refs supplied; conclusions are preliminary.")
        opinion.recommendations.append(f"Use tools {', '.join(self.allowed_tools) or 'none'}; final figures must come from deterministic engines.")
