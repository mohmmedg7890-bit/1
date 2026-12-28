"""accountant agent — general accounting and close."""
from .base import BaseAgent


class AccountantAgent(BaseAgent):
    role = 'accountant'
    specialty = 'general accounting and close'
    allowed_tools = ('accounting.ledger', 'accounting.trial_balance')
    REQUIRED_FACTS = ('trial_balance',)

    def _assess(self, facts, opinion):
        for missing in opinion.needs_evidence:
            opinion.risks.append('Cannot opine on close without a trial balance.' + f" Missing: {missing}.")
        # Deterministic, evidence-bound heuristics only:
        if facts.get("evidence_refs"):
            opinion.recommendations.append("Assess against the attached evidence refs: " + ", ".join(map(str, facts["evidence_refs"])))
        else:
            opinion.risks.append("No evidence refs supplied; conclusions are preliminary.")
        opinion.recommendations.append(f"Use tools {', '.join(self.allowed_tools) or 'none'}; final figures must come from deterministic engines.")
