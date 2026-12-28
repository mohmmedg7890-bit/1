"""Secret references: connectors store env-var NAMES, never secret values."""
from __future__ import annotations
import os


class EnvSecretRef:
    """Resolves a secret at call time from the environment only."""

    def __init__(self, env_name: str):
        self.env_name = env_name

    def resolve(self) -> str:
        value = os.environ.get(self.env_name, "")
        if not value:
            from ..core.errors import ConfigurationError
            raise ConfigurationError(f"Secret env var not set: {self.env_name}")
        return value

    def __repr__(self) -> str:  # never leak the value into logs/reprs
        return f"EnvSecretRef({self.env_name!r}, set={bool(os.environ.get(self.env_name))})"


def mask(value: str) -> str:
    text = str(value or "")
    return "****" + text[-4:] if len(text) > 4 else "****"
