"""sales_marketing agent — sales and marketing."""
from .base import BaseAgent


class SalesMarketingAgent(BaseAgent):
    role = 'sales_marketing'
    specialty = 'sales and marketing'
    allowed_tools = ('commercial.campaigns', 'commercial.crm')
    REQUIRED_FACTS = ('campaigns',)

    def _assess(self, facts, opinion):
        for missing in opinion.needs_evidence:
            opinion.risks.append('Campaign review needs campaign data.' + f" Missing: {missing}.")
        # Deterministic, evidence-bound heuristics only:
        if facts.get("evidence_refs"):
            opinion.recommendations.append("Assess against the attached evidence refs: " + ", ".join(map(str, facts["evidence_refs"])))
        else:
            opinion.risks.append("No evidence refs supplied; conclusions are preliminary.")
        opinion.recommendations.append(f"Use tools {', '.join(self.allowed_tools) or 'none'}; final figures must come from deterministic engines.")
