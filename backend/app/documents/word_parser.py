"""Word document text extraction (docx = zip of XML)."""
from __future__ import annotations
import io
import zipfile
import xml.etree.ElementTree as ET

_NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}


def extract_text(data: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        xml_bytes = zf.read("word/document.xml")
    root = ET.fromstring(xml_bytes)
    paragraphs = []
    for p in root.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p"):
        text = "".join(node.text or "" for node in p.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t"))
        if text.strip():
            paragraphs.append(text)
    return "\n".join(paragraphs)
