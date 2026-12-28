"""OCR boundary: engine is pluggable; raw text out, fields later.

No OCR engine ships in the core image by default — `NullOcrEngine` reports
honestly that OCR is unavailable rather than guessing."""
from __future__ import annotations
from dataclasses import dataclass


@dataclass
class OcrResult:
    text: str
    engine: str = ""
    confidence: float = 0.0
    available: bool = True


class NullOcrEngine:
    name = "none"

    def extract(self, data: bytes, mime: str = "") -> OcrResult:
        return OcrResult(text="", engine=self.name, confidence=0.0, available=False)


class TesseractEngine:
    """Optional tesseract via subprocess if installed (documents only)."""
    name = "tesseract"

    def extract(self, data: bytes, mime: str = "") -> OcrResult:
        import shutil, subprocess, tempfile, os
        if not shutil.which("tesseract"):
            return OcrResult(text="", engine=self.name, available=False)
        suffix = ".png" if mime.startswith("image") else ".pdf"
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as fh:
            fh.write(data)
            path = fh.name
        try:
            proc = subprocess.run(["tesseract", path, "stdout", "-l", "eng+ara"],
                                  capture_output=True, text=True, timeout=60, check=False)
            text = proc.stdout or ""
            return OcrResult(text=text, engine=self.name, available=True)
        finally:
            os.unlink(path)
