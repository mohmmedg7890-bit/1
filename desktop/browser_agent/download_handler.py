"""Downloads: confined to a local evidence folder; content validated after."""
from __future__ import annotations
import os

try:
    from .session_security import evidence_dir
except ImportError:
    from session_security import evidence_dir


def download_dir() -> str:
    path = os.environ.get("ABU_ALI_BROWSER_DOWNLOADS") or str(evidence_dir() / "downloads")
    os.makedirs(path, exist_ok=True)
    return path


def is_safe_download_path(path: str) -> bool:
    allowed_root = os.path.realpath(download_dir())
    target = os.path.realpath(path)
    return target == allowed_root or target.startswith(allowed_root + os.sep)
