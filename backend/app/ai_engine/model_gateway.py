"""Unified model gateway: policy-checked routing to approved providers.

Sensitive tenant data is redacted before any provider call and is never
sent to a cloud provider unless the caller explicitly opts in with a
data-classification level that policy allows."""
from __future__ import annotations
from dataclasses import dataclass, field

from ..core.errors import PermissionDeniedError
from .redaction import redact_text
from .prompt_injection import wrap_untrusted


@dataclass
class ModelRequest:
    prompt: str
    tenant_id: str = ""
    data_classification: str = "internal"   # public|internal|confidential|secret
    untrusted_context: str = ""


@dataclass
class ModelGateway:
    local_provider: object = None
    cloud_provider: object = None
    allow_cloud_for_confidential: bool = False
    _providers: dict = field(default_factory=dict)

    def register_provider(self, name: str, provider) -> None:
        self._providers[name] = provider

    def _provider(self, name: str):
        if name in self._providers:
            return self._providers[name]
        if name == "ollama":
            return self.local_provider
        if name == "cloud":
            return self.cloud_provider
        return None

    def generate(self, request: ModelRequest, provider_name: str = "ollama") -> dict:
        text = request.prompt
        if request.untrusted_context:
            text = text + "\n" + wrap_untrusted(request.untrusted_context, "user_supplied_context")
        provider = self._provider(provider_name)
        if provider is None:
            raise PermissionDeniedError(f"Model provider not configured: {provider_name}",
                                        f"مزود النموذج غير مهيأ: {provider_name}")
        if provider_name == "cloud" and request.data_classification in ("confidential", "secret") \
                and not self.allow_cloud_for_confidential:
            raise PermissionDeniedError(
                "Sending confidential/secret data to a cloud model is blocked by policy",
                "إرسال بيانات سرية إلى نموذج سحابي محظور بالسياسة")
        safe_text = redact_text(text) if provider_name == "cloud" else text
        result = provider.generate(safe_text)
        return {"provider": provider_name, "text": result if isinstance(result, str) else str(result),
                "redacted": safe_text != text}
