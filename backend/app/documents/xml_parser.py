"""XML parsing with XXE protections (no external entities, bounded size)."""
from __future__ import annotations
import xml.etree.ElementTree as ET

MAX_BYTES = 10 * 1024 * 1024


def parse_xml(data: bytes) -> dict:
    if len(data) > MAX_BYTES:
        raise ValueError("XML exceeds size limit")
    lowered = data.lower()
    if b"<!entity" in lowered or b"<!doctype" in lowered:
        raise ValueError("DOCTYPE/ENTITY declarations are forbidden (XXE protection)")
    root = ET.fromstring(data)
    return _to_dict(root)


def _to_dict(element) -> dict:
    children: dict = {}
    for child in element:
        value = _to_dict(child)
        if child.tag in children:
            existing = children[child.tag]
            if isinstance(existing, list):
                existing.append(value)
            else:
                children[child.tag] = [existing, value]
        else:
            children[child.tag] = value
    result = {**children}
    text = (element.text or "").strip()
    if text:
        result["_text"] = text
    if element.attrib:
        result["_attrs"] = dict(element.attrib)
    return result
