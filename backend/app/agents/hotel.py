"""hotel_manager agent — hotel operations."""
from .base import BaseAgent


class HotelAgent(BaseAgent):
    role = 'hotel_manager'
    specialty = 'hotel operations'
    allowed_tools = ('hotel.availability', 'hotel.metrics')
    REQUIRED_FACTS = ('reservations', 'rooms_total')

    def _assess(self, facts, opinion):
        for missing in opinion.needs_evidence:
            opinion.risks.append('Hotel opinion needs reservations and room inventory.' + f" Missing: {missing}.")
        # Deterministic, evidence-bound heuristics only:
        if facts.get("evidence_refs"):
            opinion.recommendations.append("Assess against the attached evidence refs: " + ", ".join(map(str, facts["evidence_refs"])))
        else:
            opinion.risks.append("No evidence refs supplied; conclusions are preliminary.")
        opinion.recommendations.append(f"Use tools {', '.join(self.allowed_tools) or 'none'}; final figures must come from deterministic engines.")
