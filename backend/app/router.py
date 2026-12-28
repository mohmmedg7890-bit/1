"""Route aggregation (framework-agnostic core + FastAPI adapter).

Each module exposes `HANDLERS: dict[str, callable]` with signature
handler(ctx, payload: dict) -> dict. This module builds the route table
from all modules; `register_all(app)` mounts them on FastAPI when it is
installed, so the domain layer stays testable with plain dicts."""
from __future__ import annotations

try:  # FastAPI is optional at import time (domain layer stays stdlib-only)
    from fastapi import Body, Request
except Exception:  # pragma: no cover
    Body = None  # type: ignore[assignment]
    Request = None  # type: ignore[assignment]

MODULE_ROUTERS = [
    "identity", "ai_engine", "governance", "accounting", "billing",
    "taxation", "hospitality", "real_estate", "tourism_accommodation",
    "commercial", "investment", "people", "procurement", "documents",
    "knowledge", "analytics", "automation", "reporting", "integrations",
]


def build_route_table(importer=None) -> dict[str, dict[str, object]]:
    import importlib
    table: dict[str, dict[str, object]] = {}
    for name in MODULE_ROUTERS:
        try:
            module = (importer or importlib.import_module)(f"app.{name}.router")
        except Exception:
            continue
        handlers = getattr(module, "HANDLERS", None)
        if handlers:
            table[name] = dict(handlers)
    return table


def register_all(app, table: dict | None = None):
    """Mount every module handler as POST /{module}/{action} on FastAPI."""
    if Request is None or Body is None:  # pragma: no cover
        raise RuntimeError("FastAPI is required to register routes")

    table = table if table is not None else build_route_table()
    for module_name, handlers in table.items():
        for action, handler in handlers.items():
            def make_handler(fn):
                async def _handler(request: Request, payload: dict = Body(default={})):
                    from .core.tenant_context import TenantContext, get_tenant_context
                    ctx = get_tenant_context() or TenantContext(
                        company_id=str(payload.get("tenant_id") or "default"),
                        user_id=str(payload.get("actor") or "system"))
                    result = fn(ctx, payload or {})
                    return result if isinstance(result, dict) else {"result": result}
                return _handler
            app.post(f"/{module_name}/{action}", name=f"{module_name}.{action}")(make_handler(handler))
    return table
