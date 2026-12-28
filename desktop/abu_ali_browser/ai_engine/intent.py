"""Deterministic command intent parsing (AR/EN keyword rules).

Unknown commands return needs_clarification — the planner never guesses
an action from vague input."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from ..automation_engine.plans import DIAGNOSE, EXTRACT, FILL_AND_SUBMIT, NAVIGATE, SCREENSHOT

_URL_RE = re.compile(r'https?://[^\s"\']+')


@dataclass
class Intent:
    kind: str            # navigate|diagnose|extract|screenshot|submit|unknown
    slots: dict = field(default_factory=dict)
    raw: str = ""

    @property
    def needs_clarification(self) -> bool:
        return self.kind == "unknown"


def _has(text: str, *words: str) -> bool:
    return any(w in text for w in words)


def parse_command(text: str) -> Intent:
    raw = str(text or "")
    lowered = raw.lower()
    url_match = _URL_RE.search(raw)
    url = url_match.group(0) if url_match else ""
    if _has(lowered, "screenshot", "لقطة", "صورة الشاشة", "التقط"):
        return Intent(kind=SCREENSHOT, slots={"url": url}, raw=raw)
    if _has(lowered, "extract", "استخرج", "استخلص", "اجلب البيانات"):
        target = "table" if _has(lowered, "جدول", "table") else (
            "links" if _has(lowered, "روابط", "links") else "text")
        return Intent(kind=EXTRACT, slots={"url": url, "target": target}, raw=raw)
    if _has(lowered, "diagnos", "شخّص", "تشخيص", "افحص الصفحة", "حلل الصفحة"):
        return Intent(kind=DIAGNOSE, slots={"url": url}, raw=raw)
    if _has(lowered, "submit", "fill", "click", "املأ", "أرسل", "اضغط", "عبّئ"):
        return Intent(kind=FILL_AND_SUBMIT, slots={"url": url}, raw=raw)
    if _has(lowered, "open", "go to", "navigate", "افتح", "انتقل"):
        return Intent(kind=NAVIGATE, slots={"url": url}, raw=raw)
    return Intent(kind="unknown", slots={}, raw=raw)
