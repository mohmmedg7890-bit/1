"""Source fetching boundary: external content is untrusted data.

Fetched text is quarantined (prompt-injection wrapped) before any model
use — see ai_engine.prompt_injection."""
from __future__ import annotations
from dataclasses import dataclass

from ..ai_engine.prompt_injection import scan_text, wrap_untrusted


@dataclass
class FetchedSource:
    url: str
    text: str
    wrapped: str = ""
    flagged: bool = False

    def __post_init__(self):
        if self.text and not self.wrapped:
            hits = scan_text(self.text)
            self.wrapped = wrap_untrusted(self.text, source=self.url or "external")
            self.flagged = bool(hits)
