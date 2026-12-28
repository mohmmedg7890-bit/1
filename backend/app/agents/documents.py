"""documents agent — document analysis and production."""
from .base import BaseAgent


class DocumentsAgent(BaseAgent):
    role = 'documents'
    specialty = 'document analysis and production'
    allowed_tools = ('documents.extract',)
    REQUIRED_FACTS = ('documents',)

    def _assess(self, facts, opinion):
        for missing in opinion.needs_evidence:
            opinion.risks.append('Extraction needs the source documents.' + f" Missing: {missing}.")
        # Deterministic, evidence-bound heuristics only:
        if facts.get("evidence_refs"):
            opinion.recommendations.append("Assess against the attached evidence refs: " + ", ".join(map(str, facts["evidence_refs"])))
        else:
            opinion.risks.append("No evidence refs supplied; conclusions are preliminary.")
        opinion.recommendations.append(f"Use tools {', '.join(self.allowed_tools) or 'none'}; final figures must come from deterministic engines.")
