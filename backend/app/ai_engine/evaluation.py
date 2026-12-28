"""Agent quality evaluation over golden cases (CI gate, not a vibe check)."""
from __future__ import annotations
from dataclasses import dataclass


@dataclass
class EvalCase:
    text: str
    expected_intent: str
    expected_tool: str = ""


def evaluate_cases(cases, classify_fn, plan_fn=None) -> dict:
    total = correct_intent = correct_tool = 0
    failures = []
    for case in cases or []:
        total += 1
        intent = classify_fn(case.text)
        predicted = getattr(intent, "name", str(intent))
        if predicted == case.expected_intent:
            correct_intent += 1
        else:
            failures.append({"text": case.text, "expected_intent": case.expected_intent,
                             "predicted_intent": predicted})
        if plan_fn is not None and case.expected_tool:
            plan = plan_fn(intent)
            tools = [s.tool for s in getattr(plan, "steps", [])]
            if case.expected_tool in tools:
                correct_tool += 1
            else:
                failures.append({"text": case.text, "expected_tool": case.expected_tool, "tools": tools})
    denom = max(1, total)
    return {"cases": total, "intent_accuracy": correct_intent / denom,
            "tool_coverage": (correct_tool / denom) if plan_fn else None,
            "failures": failures}
