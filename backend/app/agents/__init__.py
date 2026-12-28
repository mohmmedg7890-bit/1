"""Specialist agents: deterministic roles over tools (spec: agents plan and
explain; deterministic engines compute). Each agent assesses supplied facts
and names the evidence it still needs — it never invents missing numbers."""
from .base import AgentOpinion, BaseAgent

__all__ = ["AgentOpinion", "BaseAgent"]
