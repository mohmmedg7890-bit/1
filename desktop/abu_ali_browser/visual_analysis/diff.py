"""Image comparison: byte-level metrics always; pixel diff when PIL exists."""
from __future__ import annotations

from ..security.hashing import sha256_hex


def byte_diff_ratio(a: bytes, b: bytes) -> float:
    if not a and not b:
        return 0.0
    n = max(len(a), len(b))
    if n == 0:
        return 0.0
    diff = sum(1 for i in range(n) if (a[i] if i < len(a) else 0) != (b[i] if i < len(b) else 0))
    return diff / n


def compare_images(a: bytes, b: bytes) -> dict:
    identical = sha256_hex(a) == sha256_hex(b)
    result = {"identical": identical, "byte_diff_ratio": round(byte_diff_ratio(a, b), 6),
              "size_a": len(a), "size_b": len(b), "method": "sha256+byte_diff"}
    try:
        import io

        from PIL import Image  # optional
        ia = Image.open(io.BytesIO(a)).convert("L")
        ib = Image.open(io.BytesIO(b)).convert("L")
        if ia.size != ib.size:
            result["pixel_note"] = f"size differs {ia.size} vs {ib.size}"
        else:
            pa, pb = ia.tobytes(), ib.tobytes()
            result["pixel_diff_ratio"] = round(byte_diff_ratio(pa, pb), 6)
            result["method"] = "sha256+pixel_diff(PIL)"
    except ImportError:
        result["pixel_note"] = "Pillow not installed; byte-level diff only"
    return result
