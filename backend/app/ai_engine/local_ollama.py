"""Local Ollama client (optional, on-prem). Transport is injectable for tests."""
from __future__ import annotations
import json
import os
import urllib.request


class OllamaClient:
    def __init__(self, base_url: str | None = None, model: str = "llama3.1", timeout: float = 60.0, opener=None):
        self.base_url = (base_url or os.environ.get("OLLAMA_HOST", "http://localhost:11434")).rstrip("/")
        self.model = model
        self.timeout = timeout
        self._opener = opener or urllib.request.urlopen

    def generate(self, prompt: str) -> str:
        body = json.dumps({"model": self.model, "prompt": prompt, "stream": False}).encode()
        request = urllib.request.Request(
            f"{self.base_url}/api/generate", data=body,
            headers={"Content-Type": "application/json"}, method="POST")
        with self._opener(request, timeout=self.timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        return str(payload.get("response", ""))
