"""Application lifespan: initialise services on startup, close on shutdown."""
from __future__ import annotations
from contextlib import asynccontextmanager


@asynccontextmanager
async def lifespan(app):
    # FastAPI lifespan hook. DB pools/connections are created lazily by
    # core.database on first use, so startup stays cheap and testable.
    app.state.started = True
    yield
    app.state.started = False
