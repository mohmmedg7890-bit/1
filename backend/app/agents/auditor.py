"""auditor agent — financial and internal audit."""
from .base import BaseAgent


class AuditorAgent(BaseAgent):
    role = 'auditor'
    specialty = 'financial and internal audit'
    allowed_tools = ('audit.chain', 'analytics.anomalies')
    REQUIRED_FACTS = ('audit_log', 'evidence_refs')

    def _assess(self, facts, opinion):
        for missing in opinion.needs_evidence:
            opinion.risks.append('Audit needs the intact audit chain and evidence refs.' + f" Missing: {missing}.")
        # Deterministic, evidence-bound heuristics only:
        if facts.get("evidence_refs"):
            opinion.recommendations.append("Assess against the attached evidence refs: " + ", ".join(map(str, facts["evidence_refs"])))
        else:
            opinion.risks.append("No evidence refs supplied; conclusions are preliminary.")
        opinion.recommendations.append(f"Use tools {', '.join(self.allowed_tools) or 'none'}; final figures must come from deterministic engines.")
