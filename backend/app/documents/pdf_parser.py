"""PDF text extraction (optional pypdf; honest failure otherwise)."""
from __future__ import annotations
import io


def extract_text(data: bytes) -> str:
    try:
        from pypdf import PdfReader  # optional dependency
    except ImportError:
        raise RuntimeError("pypdf is not installed; PDF text extraction unavailable")
    reader = PdfReader(io.BytesIO(data))
    pages = []
    for page in reader.pages or []:
        pages.append(page.extract_text() or "")
    return "\n".join(pages)
