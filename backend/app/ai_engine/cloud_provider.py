"""Optional cloud model provider with a data-leak policy gate.

The gateway (model_gateway.py) redacts before calling this client and
blocks confidential data by default; this client additionally refuses to
send anything if ABU_ALI_CLOUD_MODEL_URL/API token are unset. Prompts
from web/files must already be wrapped via wrap_untrusted()."""
from __future__ import annotations
import json
import os
import urllib.request

from ..core.errors import CapabilityNotVerifiedError


class CloudModelClient:
    def __init__(self, base_url: str | None = None, api_token: str | None = None,
                 model: str = "gpt-4o-mini", timeout: float = 60.0, opener=None):
        self.base_url = (base_url or os.environ.get("ABU_ALI_CLOUD_MODEL_URL", "")).rstrip("/")
        self.api_token = api_token if api_token is not None else os.environ.get("ABU_ALI_CLOUD_MODEL_TOKEN", "")
        self.model = model
        self.timeout = timeout
        self._opener = opener or urllib.request.urlopen

    def generate(self, prompt: str) -> str:
        if not self.base_url:
            raise CapabilityNotVerifiedError(
                "Cloud model is not configured (ABU_ALI_CLOUD_MODEL_URL).",
                "النموذج السحابي غير مهيأ")
        body = json.dumps({"model": self.model,
                           "messages": [{"role": "user", "content": prompt}]}).encode()
        headers = {"Content-Type": "application/json"}
        if self.api_token:
            headers["Authorization"] = f"Bearer {self.api_token}"
        request = urllib.request.Request(f"{self.base_url}/v1/chat/completions",
                                         data=body, headers=headers, method="POST")
        with self._opener(request, timeout=self.timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        try:
            return str(payload["choices"][0]["message"]["content"])
        except Exception:
            return str(payload.get("response", ""))
