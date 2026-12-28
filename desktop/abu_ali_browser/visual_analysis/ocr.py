"""OCR boundary: honest availability (no engine = no invented text)."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class OcrResult:
    text: str = ""
    engine: str = "none"
    available: bool = False


class NullOcr:
    name = "none"

    def read(self, image_bytes: bytes) -> OcrResult:
        return OcrResult(text="", engine=self.name, available=False)


class TesseractOcr:
    name = "tesseract"

    def read(self, image_bytes: bytes) -> OcrResult:
        import os
        import shutil
        import subprocess
        import tempfile
        if not shutil.which("tesseract"):
            return OcrResult(engine=self.name, available=False)
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as fh:
            fh.write(image_bytes)
            path = fh.name
        try:
            proc = subprocess.run(["tesseract", path, "stdout", "-l", "eng+ara"],
                                  capture_output=True, text=True, timeout=60, check=False)
            return OcrResult(text=proc.stdout or "", engine=self.name, available=True)
        finally:
            os.unlink(path)
