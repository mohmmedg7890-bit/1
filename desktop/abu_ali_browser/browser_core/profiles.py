"""Chromium profile directories (per-session user-data-dir)."""
from __future__ import annotations

import os
import re
from pathlib import Path


def _safe_name(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "-", str(name or "default")).strip("-.") or "default"
    return cleaned[:60]


class ProfileManager:
    def __init__(self, root: str | None = None):
        env_root = os.environ.get("ABU_ALI_BROWSER_ROOT", "")
        self.root = Path(root or env_root or (Path.home() / ".abu_ali_browser")).expanduser()

    def profile_dir(self, name: str) -> Path:
        return self.root / "profiles" / _safe_name(name)

    def ensure(self, name: str) -> Path:
        path = self.profile_dir(name)
        path.mkdir(parents=True, exist_ok=True)
        return path

    def evidence_dir(self) -> Path:
        path = self.root / "evidence"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def audit_path(self) -> Path:
        path = self.root / "audit"
        path.mkdir(parents=True, exist_ok=True)
        return path / "audit.jsonl"
