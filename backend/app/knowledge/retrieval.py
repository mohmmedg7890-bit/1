"""Retrieval ranked by source tier first, then keyword overlap."""
from __future__ import annotations
import re


def _tokens(text: str) -> set:
    return set(re.findall(r"[A-Za-z0-9_]+|[\u0600-\u06FF]+", (text or "").lower()))


def retrieve(documents: list, query: str, tiers: dict | None = None, limit: int = 5) -> list[dict]:
    q_tokens = _tokens(query)
    scored = []
    for doc in documents or []:
        overlap = len(q_tokens & _tokens(doc.title + " " + doc.content))
        tier = (tiers or {}).get(doc.source_id, 3)
        scored.append({"document": doc, "score": overlap, "tier": tier})
    scored.sort(key=lambda s: (s["tier"], -s["score"]))
    return [{"document_id": s["document"].id, "title": s["document"].title,
             "score": s["score"], "tier": s["tier"],
             "excerpt": s["document"].content[:240]} for s in scored[:limit]]
