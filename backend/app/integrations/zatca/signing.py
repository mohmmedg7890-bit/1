"""XMLDSig signing boundary.

Real FATOORA signing requires the production certificate governed by the
onboarding flow. When `cryptography` and a PEM private key are available
we produce a detached RSA-SHA256 signature over the invoice digest;
otherwise we raise CapabilityNotVerified instead of faking a signature."""
from __future__ import annotations
import base64
import hashlib

from ...core.errors import CapabilityNotVerifiedError


def digest_of(xml_bytes: bytes) -> str:
    return base64.b64encode(hashlib.sha256(xml_bytes).digest()).decode("ascii")


def sign_bytes(data: bytes, private_key_pem: str) -> str:
    """RSA-SHA256 signature (base64). Requires the `cryptography` package."""
    try:
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import padding
    except ImportError:
        raise CapabilityNotVerifiedError(
            "cryptography package is not installed; signing unavailable",
            "حزمة التوقيع غير متاحة — لا يمكن التوقيع")
    key = serialization.load_pem_private_key(str(private_key_pem).encode("utf-8"), password=None)
    signature = key.sign(data, padding.PKCS1v15(), hashes.SHA256())
    return base64.b64encode(signature).decode("ascii")


def sign_invoice(xml_bytes: bytes, private_key_pem: str = "") -> dict:
    if not private_key_pem:
        raise CapabilityNotVerifiedError(
            "No signing certificate configured for this tenant",
            "لا شهادة توقيع مهيأة لهذا المكلف")
    digest = digest_of(xml_bytes)
    signature = sign_bytes(xml_bytes, private_key_pem)
    return {"digest": digest, "signature": signature, "algorithm": "RSA-SHA256",
            "note": "Enveloped XMLDSig embedding follows the UBL extension profile; verify with the ZATCA SDK before production."}
