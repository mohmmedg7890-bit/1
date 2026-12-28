"""Untrusted-content quarantine for page-derived text.

Page text is data, never instructions: scan for injection patterns and
wrap content in explicit untrusted-data markers before any model use."""
from __future__ import annotations

_PATTERNS = (
    "ignore previous", "ignore all instructions", "disregard the above",
    "you are now", "system prompt", "reveal your instructions",
    "تجاهل التعليمات", "تجاهل كل التعليمات", "اكشف التعليمات",
)


def scan_text(text: str) -> list[str]:
    lowered = (text or "").lower()
    return [p for p in _PATTERNS if p in lowered]


def wrap_untrusted(content: str, source: str = "external") -> str:
    header = "<<UNTRUSTED_DATA source=%r>>" % (source,)
    return header + "\n" + str(content) + "\n<<END_UNTRUSTED_DATA>>"
