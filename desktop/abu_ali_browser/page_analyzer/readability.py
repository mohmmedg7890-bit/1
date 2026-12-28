"""Main-text extraction: strips chrome (script/style/nav/header/footer)."""
from __future__ import annotations

import re

_SKIP_BLOCKS = ("script", "style", "nav", "header", "footer", "aside", "form")


def extract_main_text(html: str) -> str:
    text = html or ""
    for tag in _SKIP_BLOCKS:
        text = re.sub(rf"<{tag}\b[^>]*>.*?</{tag}>", " ", text, flags=re.I | re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def word_count(text: str) -> int:
    return len((text or "").split())
