"""AI engine route handlers: chat (orchestrated, evidence-bound) + intent."""
from __future__ import annotations

from .intent import classify_intent
from .orchestrator import Orchestrator
from .tool_registry import Tool, ToolRegistry


def _chat(ctx, payload):
    registry = ToolRegistry()
    tools = payload.get("_tools") or {}
    for name, spec in (tools.items() if isinstance(tools, dict) else []):
        registry.register(Tool(name=name, description=str(spec.get("description", "")),
                               handler=spec.get("handler"),
                               allowed_roles=tuple(spec.get("allowed_roles", ("*",))),
                               risk=spec.get("risk")))
    orchestrator = Orchestrator(registry, required_refs=payload.get("required_refs") or [])
    result = orchestrator.run(str(payload.get("message", "")), ctx, payload.get("inputs") or {})
    return {"ok": True, **result.to_dict()}


def _intent(ctx, payload):
    intent = classify_intent(str(payload.get("text", "")))
    return {"intent": intent.name, "level": intent.level, "keywords": intent.keywords_matched}


HANDLERS = {"chat": _chat, "intent": _intent}
