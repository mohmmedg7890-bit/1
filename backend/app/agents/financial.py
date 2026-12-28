"""finance_manager agent — treasury, liquidity, financing."""
from .base import BaseAgent


class FinancialAgent(BaseAgent):
    role = 'finance_manager'
    specialty = 'treasury, liquidity, financing'
    allowed_tools = ('accounting.cash', 'accounting.ratios')
    REQUIRED_FACTS = ('cash_balance', 'obligations_due')

    def _assess(self, facts, opinion):
        for missing in opinion.needs_evidence:
            opinion.risks.append('Liquidity opinion needs cash and upcoming obligations.' + f" Missing: {missing}.")
        # Deterministic, evidence-bound heuristics only:
        if facts.get("evidence_refs"):
            opinion.recommendations.append("Assess against the attached evidence refs: " + ", ".join(map(str, facts["evidence_refs"])))
        else:
            opinion.risks.append("No evidence refs supplied; conclusions are preliminary.")
        opinion.recommendations.append(f"Use tools {', '.join(self.allowed_tools) or 'none'}; final figures must come from deterministic engines.")
