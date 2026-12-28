"""Session security: loopback token, user-scoped dirs, no credential storage."""
from __future__ import annotations
import os
import secrets
from pathlib import Path


def new_token() -> str:
    return secrets.token_urlsafe(32)


def token_valid(provided: str, expected: str) -> bool:
    import hmac
    return bool(provided) and hmac.compare_digest(str(provided), str(expected))


def profile_dir() -> Path:
    base = os.environ.get("ABU_ALI_BROWSER_PROFILE") or str(Path.home() / ".abu_ali" / "browser_profile")
    path = Path(base)
    path.mkdir(parents=True, exist_ok=True)
    return path


def evidence_dir() -> Path:
    base = os.environ.get("ABU_ALI_BROWSER_EVIDENCE") or str(Path.home() / ".abu_ali" / "browser_evidence")
    path = Path(base)
    path.mkdir(parents=True, exist_ok=True)
    return path


def assert_loopback_host(host: str) -> None:
    if host not in ("127.0.0.1", "localhost", "::1"):
        raise PermissionError("Browser agent bridge must bind to loopback only")
