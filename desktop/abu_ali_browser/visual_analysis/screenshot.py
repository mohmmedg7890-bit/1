"""Screenshot evidence storage with SHA-256 fingerprints.

PNG dimensions are parsed from the IHDR chunk with stdlib struct —
no imaging library required."""
from __future__ import annotations

import struct
import time
from dataclasses import dataclass
from pathlib import Path

from ..security.hashing import sha256_hex


@dataclass
class EvidenceRef:
    path: str
    sha256: str
    size_bytes: int
    width: int | None = None
    height: int | None = None
    captured_at: float = 0.0

    def to_dict(self) -> dict:
        return {"path": self.path, "sha256": self.sha256, "size_bytes": self.size_bytes,
                "width": self.width, "height": self.height, "captured_at": self.captured_at}


def png_dimensions(data: bytes) -> tuple[int | None, int | None]:
    if len(data) >= 24 and data[:8] == b"\x89PNG\r\n\x1a\n":
        width, height = struct.unpack(">II", data[16:24])
        return width, height
    return None, None


def save_screenshot(data: bytes, evidence_dir: str | Path, prefix: str = "shot") -> EvidenceRef:
    folder = Path(evidence_dir)
    folder.mkdir(parents=True, exist_ok=True)
    digest = sha256_hex(data)
    width, height = png_dimensions(data)
    path = folder / f"{prefix}_{int(time.time())}_{digest[:12]}.png"
    path.write_bytes(data)
    return EvidenceRef(path=str(path), sha256=digest, size_bytes=len(data),
                       width=width, height=height, captured_at=time.time())
