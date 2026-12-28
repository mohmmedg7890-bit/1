"""Deterministic intent classification (keyword scoring, Arabic + English)."""
from __future__ import annotations
from dataclasses import dataclass

_INTENTS = {
    "tax_calculate": ("ضريبة", "vat", "إقرار", "زكاة", "tax", "return"),
    "hotel_reservation": ("حجز", "غرفة", "نزيل", "reservation", "room", "guest", "إشغال"),
    "accounting_query": ("قيد", "دفتر", "أستاذ", "journal", "ledger", "رصيد", "balance"),
    "real_estate": ("عقار", "إيجار", "مستأجر", "lease", "property", "tenant"),
    "tourism_report": ("سياحة", "رصد", "ترخيص", "tourism", "licensing", "accommodation"),
    "report_request": ("تقرير", "report", "ملخص", "summary"),
    "approval_request": ("اعتماد", "موافقة", "approve", "approval"),
}
_GENERIC = ("مساعدة", "help")


@dataclass
class Intent:
    name: str
    scores: dict
    keywords_matched: list

    @property
    def level(self) -> str:
        top = max(self.scores.values(), default=0)
        if top >= 3:
            return "high"
        if top >= 1:
            return "medium"
        return "insufficient_evidence"


def classify_intent(text: str) -> Intent:
    lowered = str(text or "").lower()
    scores, matched = {}, []
    for intent, keywords in _INTENTS.items():
        score = 0
        for kw in keywords:
            if kw.lower() in lowered:
                score += 1
                matched.append(kw)
        scores[intent] = score
    best = max(scores, key=scores.get) if scores else "general"
    if scores.get(best, 0) == 0:
        best = "general"
    return Intent(name=best, scores=scores, keywords_matched=sorted(set(matched)))
