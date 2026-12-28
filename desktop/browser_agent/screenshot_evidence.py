"""Screenshot evidence: store bytes locally with a SHA-256 fingerprint."""
from __future__ import annotations
import hashlib
import os
import time
from dataclasses import dataclass

try:
    from .session_security import evidence_dir
except ImportError:
    from session_security import evidence_dir


@dataclass
class Evidence:
    path: str
    sha256: str
    kind: str = "screenshot"
    captured_at: float = 0.0
    size_bytes: int = 0


def save_evidence(data: bytes, kind: str = "screenshot", subdir: str = "screenshots") -> Evidence:
    digest = hashlib.sha256(data).hexdigest()
    folder = evidence_dir() / subdir
    folder.mkdir(parents=True, exist_ok=True)
    suffix = ".png" if kind == "screenshot" else ".bin"
    path = folder / f"{kind}_{int(time.time())}_{digest[:12]}{suffix}"
    path.write_bytes(data)
    return Evidence(path=str(path), sha256=digest, kind=kind,
                    captured_at=time.time(), size_bytes=len(data))


def capture_with_driver(driver, subdir: str = "screenshots") -> Evidence:
    data = driver.get_screenshot_as_png()
    return save_evidence(data, kind="screenshot", subdir=subdir)
