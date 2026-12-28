"""Orchestrator: intent -> plan -> deterministic tools -> evidence ->
verification. The LLM (if any) only explains; numbers come from tools."""
from __future__ import annotations
from dataclasses import dataclass, field

from .confidence import assess_coverage
from .evidence import Evidence, EvidenceBundle
from .intent import classify_intent
from .task_planner import plan_tasks
from .tool_executor import execute_tool
from .verification import verified_numbers_only


@dataclass
class OrchestrationResult:
    intent: str
    plan: dict = field(default_factory=dict)
    steps: list = field(default_factory=list)
    evidence_refs: list = field(default_factory=list)
    claims: list = field(default_factory=list)
    assumptions: list = field(default_factory=list)
    exceptions: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return {"intent": self.intent, "plan": self.plan, "steps": self.steps,
                "evidence_refs": self.evidence_refs, "claims": self.claims,
                "assumptions": self.assumptions, "exceptions": self.exceptions}


class Orchestrator:
    def __init__(self, registry, required_refs: list[str] | None = None):
        self.registry = registry
        self.required_refs = required_refs or []

    def run(self, goal: str, ctx, goal_inputs: dict | None = None) -> OrchestrationResult:
        intent = classify_intent(goal)
        plan = plan_tasks(intent, goal_inputs or {})
        result = OrchestrationResult(intent=intent.name, plan=plan.to_dict())
        if plan.blocked:
            result.exceptions.extend(plan.blockers)
            return result
        bundle = EvidenceBundle()
        for step in plan.steps:
            if not step.tool:
                result.steps.append({"order": step.order, "action": step.action, "status": "skipped_no_tool"})
                continue
            try:
                executed = execute_tool(self.registry, step.tool, ctx, goal_inputs or {})
            except Exception as exc:
                result.steps.append({"order": step.order, "action": step.action, "status": "failed", "error": str(exc)})
                result.exceptions.append(f"Step {step.order} ({step.tool}) failed: {exc}")
                continue
            result.steps.append({"order": step.order, "action": step.action, "status": executed.get("status")})
            tool_result = executed.get("result") or {}
            if isinstance(tool_result, dict):
                for ref in tool_result.get("evidence_refs", []):
                    bundle.add(Evidence(source_type="tool", source_ref=str(ref)))
                for claim in tool_result.get("claims", []):
                    result.claims.append(claim)
        coverage = assess_coverage(self.required_refs, bundle.refs())
        result.evidence_refs = bundle.refs()
        result.assumptions.append(f"Evidence coverage: {coverage}")
        verified = verified_numbers_only({"claims": result.claims}, set(bundle.refs()))
        result.claims = verified["claims"]
        if verified["unverified_claim_count"]:
            result.exceptions.append(
                f"{verified['unverified_claim_count']} numeric claim(s) lacked evidence and were stripped.")
        return result
