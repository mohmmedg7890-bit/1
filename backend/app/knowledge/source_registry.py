"""Official-first source registry."""
from __future__ import annotations

from ..core.errors import NotFoundError
from .models import KnowledgeSource


class SourceRegistry:
    def __init__(self):
        self.sources: dict[str, KnowledgeSource] = {}

    def register(self, source: KnowledgeSource) -> KnowledgeSource:
        self.sources[source.id] = source
        return source

    def tier_rank(self, source_id: str) -> int:
        source = self.sources.get(source_id)
        if source is None:
            raise NotFoundError(f"Knowledge source not found: {source_id}")
        return int(source.tier)

    def official_sources(self) -> list[KnowledgeSource]:
        return sorted((s for s in self.sources.values() if s.tier == 1),
                      key=lambda s: s.name)
