"""Upload validation: blocked extensions, size caps, magic bytes.

Validation only *plans* an upload; actual file injection into a page
goes through automation preview + execution gate."""
from __future__ import annotations

import os

BLOCKED_EXTENSIONS = {".exe", ".msi", ".bat", ".cmd", ".sh", ".ps1", ".dll",
                      ".apk", ".scr", ".com", ".jar", ".vbs", ".js"}
_MAGIC = {".pdf": b"%PDF", ".png": b"\x89PNG", ".jpg": b"\xff\xd8", ".jpeg": b"\xff\xd8"}
MAX_BYTES = 25 * 1024 * 1024


def validate_upload(name: str, data: bytes | None = None, max_bytes: int = MAX_BYTES) -> list[str]:
    errors = []
    ext = os.path.splitext(str(name or ""))[1].lower()
    if ext in BLOCKED_EXTENSIONS:
        errors.append(f"Executable uploads are blocked: {ext}")
        return errors
    if data is not None:
        if not data:
            errors.append("Empty file")
        elif len(data) > max_bytes:
            errors.append(f"File exceeds {max_bytes} bytes limit")
        elif ext in _MAGIC and not data.startswith(_MAGIC[ext]):
            errors.append("File content does not match its extension (magic bytes)")
    return errors


def plan_upload(path: str, target_url: str = "", selector: str = "") -> dict:
    errors = validate_upload(path)
    return {"path": str(path), "target_url": target_url, "selector": selector,
            "valid": not errors, "errors": errors,
            "requires": ["preview", "permission grant", "approval ticket"]}
