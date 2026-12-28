"""tax agent — VAT preparation and filing readiness."""
from .base import BaseAgent


class TaxAgent(BaseAgent):
    role = 'tax'
    specialty = 'VAT preparation and filing readiness'
    allowed_tools = ('tax.calculate', 'tax.report')
    REQUIRED_FACTS = ('period_invoices', 'taxpayer')

    def _assess(self, facts, opinion):
        for missing in opinion.needs_evidence:
            opinion.risks.append('Tax readiness needs period invoices and taxpayer scope.' + f" Missing: {missing}.")
        # Deterministic, evidence-bound heuristics only:
        if facts.get("evidence_refs"):
            opinion.recommendations.append("Assess against the attached evidence refs: " + ", ".join(map(str, facts["evidence_refs"])))
        else:
            opinion.risks.append("No evidence refs supplied; conclusions are preliminary.")
        opinion.recommendations.append(f"Use tools {', '.join(self.allowed_tools) or 'none'}; final figures must come from deterministic engines.")
