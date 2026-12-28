"""Downloads land only inside the managed downloads directory."""
from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path

from ..browser_core.profiles import ProfileManager

_CONTROL = re.compile(r"[\x00-\x1f\x7f]")
_SEPARATORS = re.compile(r"[\\/]+")


def sanitize_filename(name: str) -> str:
    base = _SEPARATORS.split(str(name or ""))[-1]
    base = _CONTROL.sub("", base).strip().strip(".")
    if not base or base in (".", ".."):
        base = "download"
    return base[:180]


class DownloadManager:
    def __init__(self, root: str | None = None, profiles: ProfileManager | None = None):
        self.profiles = profiles or ProfileManager(root)
        self.root = Path(self.profiles.root) / "downloads"

    def download_dir(self) -> Path:
        self.root.mkdir(parents=True, exist_ok=True)
        return self.root

    def target_path(self, filename: str) -> Path:
        return self.download_dir() / sanitize_filename(filename)

    def is_within(self, path: str | Path) -> bool:
        root = os.path.realpath(self.download_dir())
        target = os.path.realpath(str(path))
        return target == root or target.startswith(root + os.sep)

    def validate(self, path: str | Path, max_bytes: int = 100 * 1024 * 1024) -> list[str]:
        errors = []
        target = Path(path)
        if not self.is_within(target):
            errors.append("Download path escapes the managed downloads directory")
        if not target.exists():
            errors.append("Downloaded file does not exist")
            return errors
        if target.stat().st_size > max_bytes:
            errors.append(f"Download exceeds size cap ({max_bytes} bytes)")
        return errors

    def register(self, path: str | Path) -> dict:
        target = Path(path)
        data = target.read_bytes()
        return {"path": str(target), "size_bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest()}
