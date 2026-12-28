"""Clearance workflow: validate -> chain -> sign -> clear (B2B) / report (B2C)."""
from __future__ import annotations
import base64
import uuid

from ...core.errors import CapabilityNotVerifiedError
from .onboarding import OnboardingState, can_clear, can_report
from .sequence_hash import InvoiceChain
from .signing import sign_invoice
from .validation_sdk import assert_valid


def prepare_and_submit(xml_bytes: bytes, client, chain: InvoiceChain, tenant_id: str,
                       onboarding: OnboardingState, b2b: bool, private_key_pem: str = "") -> dict:
    assert_valid(xml_bytes)
    if b2b and not can_clear(onboarding):
        raise CapabilityNotVerifiedError(
            "Tenant is not production-ready for clearance (onboarding incomplete)",
            "المكلف غير جاهز إنتاجياً للمقاصة")
    if not b2b and not can_report(onboarding):
        raise CapabilityNotVerifiedError(
            "Tenant is not approved even for compliance reporting",
            "المكلف غير معتمد للإبلاغ التجريبي")
    signed = sign_invoice(xml_bytes, private_key_pem)
    chain_info = chain.next(tenant_id, xml_bytes)
    xml_b64 = base64.b64encode(xml_bytes).decode("ascii")
    invoice_uuid = str(uuid.uuid4())
    if b2b:
        response = client.clearance(xml_b64, invoice_uuid,
                                    chain_info["invoice_counter_value"],
                                    chain_info["previous_invoice_hash"])
        mode = "clearance"
    else:
        response = client.reporting(xml_b64, invoice_uuid,
                                    chain_info["invoice_counter_value"],
                                    chain_info["previous_invoice_hash"])
        mode = "reporting"
    return {"mode": mode, "uuid": invoice_uuid, "digest": signed["digest"],
            "icv": chain_info["invoice_counter_value"], "pih": chain_info["previous_invoice_hash"],
            "zatca_response": response}
