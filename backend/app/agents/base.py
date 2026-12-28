"""Shared agent contract."""
from __future__ import annotations
from dataclasses import dataclass, field


@dataclass
class AgentOpinion:
    role: str
    recommendations: list = field(default_factory=list)
    risks: list = field(default_factory=list)
    needs_evidence: list = field(default_factory=list)
    evidence_refs: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return {"role": self.role, "recommendations": self.recommendations,
                "risks": self.risks, "needs_evidence": self.needs_evidence,
                "evidence_refs": self.evidence_refs}


class BaseAgent:
    role = "base"
    specialty = ""
    allowed_tools: tuple = ()
    REQUIRED_FACTS: tuple = ()

    def assess(self, facts: dict | None = None) -> AgentOpinion:
        facts = facts or {}
        opinion = AgentOpinion(role=self.role, evidence_refs=list(facts.get("evidence_refs", [])))
        for key in self.REQUIRED_FACTS:
            if key not in facts or facts.get(key) in (None, "", []):
                opinion.needs_evidence.append(key)
        self._assess(facts, opinion)
        return opinion

    def _assess(self, facts, opinion):  # overridden per agent
        opinion.recommendations.append(f"[{self.role}] Review supplied facts within specialty: {self.specialty}")
