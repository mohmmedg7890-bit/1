"""Word export via optional python-docx."""
from __future__ import annotations
import io


def to_docx(title: str, paragraphs: list[str]) -> bytes:
    try:
        import docx  # python-docx
    except ImportError:
        raise RuntimeError("python-docx is not installed; Word export unavailable")
    document = docx.Document()
    document.add_heading(title, level=1)
    for paragraph in paragraphs or []:
        document.add_paragraph(str(paragraph))
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()
