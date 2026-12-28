"""browser agent — authorised browser diagnostics (read-only first)."""
from .base import BaseAgent


class BrowserAgent(BaseAgent):
    role = 'browser'
    specialty = 'authorised browser diagnostics (read-only first)'
    allowed_tools = ('browser.diagnose',)
    REQUIRED_FACTS = ('allowed_domains',)

    def _assess(self, facts, opinion):
        for missing in opinion.needs_evidence:
            opinion.risks.append('Browser work needs an explicit domain allowlist.' + f" Missing: {missing}.")
        # Deterministic, evidence-bound heuristics only:
        if facts.get("evidence_refs"):
            opinion.recommendations.append("Assess against the attached evidence refs: " + ", ".join(map(str, facts["evidence_refs"])))
        else:
            opinion.risks.append("No evidence refs supplied; conclusions are preliminary.")
        opinion.recommendations.append(f"Use tools {', '.join(self.allowed_tools) or 'none'}; final figures must come from deterministic engines.")
