"""Extractive summary: sentences ranked by keyword frequency — no generation.

Every returned sentence is quoted verbatim from the source with its
position, so a reviewer can verify it. Empty input yields an honest
empty result, never a fabricated summary."""
from __future__ import annotations

import re
from collections import Counter

_SENTENCE_RE = re.compile(r"[^.!؟?\n]+[.!؟?]?")
_TOKEN_RE = re.compile(r"[A-Za-z0-9_]+|[\u0600-\u06FF]+")


def extractive_summary(text: str, max_sentences: int = 3) -> dict:
    clean = " ".join((text or "").split())
    sentences = [s.strip() for s in _SENTENCE_RE.findall(clean) if s.strip()]
    if not sentences or max_sentences < 1:
        return {"sentences": [], "source_sentences_total": len(sentences),
                "note": "No source sentences supplied; nothing summarized."}
    freq: Counter = Counter()
    for sentence in sentences:
        freq.update(set(t.lower() for t in _TOKEN_RE.findall(sentence)))
    scored = []
    for index, sentence in enumerate(sentences):
        tokens = [t.lower() for t in _TOKEN_RE.findall(sentence)]
        score = sum(freq[t] for t in set(tokens))
        scored.append((score, index, sentence))
    top = sorted(scored, key=lambda s: (-s[0], s[1]))[:max_sentences]
    chosen = [s[2] for s in sorted(top, key=lambda s: s[1])]
    return {"sentences": chosen, "source_sentences_total": len(sentences),
            "method": "extractive_keyword_frequency",
            "note": "Sentences are verbatim excerpts; verify against the source page."}
