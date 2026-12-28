"""Knowledge route handlers."""
from __future__ import annotations
from dataclasses import asdict

from .models import KnowledgeDocument
from .retrieval import retrieve


def _search(ctx, payload):
    docs = [KnowledgeDocument(source_id=str(d.get("source_id", "")),
                              title=str(d.get("title", "")),
                              content=str(d.get("content", "")))
            for d in payload.get("documents", [])]
    tiers = {str(k): int(v) for k, v in (payload.get("tiers") or {}).items()}
    return {"ok": True, "results": retrieve(docs, str(payload.get("query", "")), tiers)}


HANDLERS = {"search": _search}
