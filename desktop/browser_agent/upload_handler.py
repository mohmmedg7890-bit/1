"""Uploads: executables refused; uploads go through the document pipeline."""
from __future__ import annotations

BLOCKED_EXTENSIONS = {".exe", ".msi", ".bat", ".cmd", ".sh", ".ps1", ".dll", ".apk", ".scr", ".com"}


def validate_upload_path(path: str) -> list[str]:
    errors = []
    ext = os.path.splitext(str(path))[1].lower()
    if ext in BLOCKED_EXTENSIONS:
        errors.append(f"Executable uploads are blocked: {ext}")
    return errors


import os  # local import kept at bottom for single-file reuse
