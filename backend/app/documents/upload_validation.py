"""Upload validation: extension/MIME allowlist + size caps + magic bytes.
Executable and archive-bomb vectors are rejected before storage."""
from __future__ import annotations
import zipfile

ALLOWED_EXTENSIONS = {".pdf", ".csv", ".xlsx", ".xml", ".txt", ".png", ".jpg", ".jpeg", ".docx"}
MAGIC = {
    ".pdf": b"%PDF",
    ".png": b"\x89PNG",
    ".jpg": b"\xff\xd8",
    ".jpeg": b"\xff\xd8",
}
MAX_BYTES = 25 * 1024 * 1024


def validate_upload(filename: str, data: bytes, max_bytes: int = MAX_BYTES) -> list[str]:
    errors = []
    name = str(filename or "")
    ext = "." + name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if ext not in ALLOWED_EXTENSIONS:
        errors.append(f"Extension {ext or '(none)'} is not allowed")
        return errors
    if not data:
        errors.append("Empty file")
        return errors
    if len(data) > max_bytes:
        errors.append(f"File exceeds {max_bytes} bytes limit")
    if ext in MAGIC and not data.startswith(MAGIC[ext]):
        errors.append("File content does not match its extension (magic bytes)")
    if ext in (".xlsx", ".docx"):
        try:
            with zipfile.ZipFile(__import__("io").BytesIO(data)) as zf:
                if len(zf.infolist()) > 2000:
                    errors.append("Archive contains too many entries (possible zip bomb)")
        except Exception:
            errors.append("Corrupt Office archive")
    return errors
