"""FastAPI entry point.

The domain layer (all modules) is importable and testable without
FastAPI; this module wires it to HTTP only when FastAPI is installed
(`pip install -e ".[backend]"`)."""
from __future__ import annotations

from .core.health import health_payload


def create_app():
    try:
        from fastapi import FastAPI
    except ImportError as exc:
        raise ImportError(
            'FastAPI is not installed. Run: pip install -e ".[backend]"') from exc
    from .lifespan import lifespan
    from .router import register_all

    app = FastAPI(title="Abu Ali AI", version="1.0.0", lifespan=lifespan)

    from fastapi.responses import JSONResponse

    from .core.errors import AppError

    @app.exception_handler(AppError)
    async def _app_error_handler(request, exc: AppError):
        # Domain errors carry their HTTP status + bilingual payload
        # (core/errors.py); without this handler they surface as bare 500s.
        return JSONResponse(status_code=exc.status, content=exc.to_dict())

    routes = register_all(app)

    @app.get("/health")
    def health():
        payload = health_payload()
        payload["modules"] = sorted(routes)
        return payload

    @app.get("/")
    def root():
        return {"service": "Abu Ali AI", "modules": sorted(routes),
                "docs": "/docs", "health": "/health"}
    return app


try:
    app = create_app()
except Exception:  # domain tests import app.main without FastAPI installed
    app = None
