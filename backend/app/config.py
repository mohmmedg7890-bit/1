"""Unified environment-based configuration (no secrets in code)."""
from __future__ import annotations
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    environment: str = "development"          # development|test|staging|production
    database_dsn: str = ""                     # ABU_ALI_POSTGRES_DSN
    redis_url: str = ""
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    business_timezone: str = "Asia/Riyadh"
    session_secret_ref: str = ""               # name of env var holding the secret
    ai_provider: str = "none"                  # none|ollama|cloud
    ollama_base_url: str = "http://localhost:11434"
    cloud_model_url: str = ""
    max_upload_bytes: int = 25 * 1024 * 1024
    kill_switch_sensitive_actions: bool = False

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            environment=os.environ.get("ABU_ALI_ENV", "development"),
            database_dsn=os.environ.get("ABU_ALI_POSTGRES_DSN", ""),
            redis_url=os.environ.get("ABU_ALI_REDIS_URL", ""),
            api_host=os.environ.get("ABU_ALI_API_HOST", "0.0.0.0"),
            api_port=int(os.environ.get("ABU_ALI_API_PORT", "8000")),
            business_timezone=os.environ.get("ABU_ALI_BUSINESS_TIMEZONE", "Asia/Riyadh"),
            session_secret_ref=os.environ.get("ABU_ALI_SESSION_SECRET", ""),
            ai_provider=os.environ.get("ABU_ALI_AI_PROVIDER", "none"),
            ollama_base_url=os.environ.get("OLLAMA_HOST", "http://localhost:11434"),
            cloud_model_url=os.environ.get("ABU_ALI_CLOUD_MODEL_URL", ""),
            kill_switch_sensitive_actions=os.environ.get("ABU_ALI_KILL_SWITCH", "") == "1",
        )

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


def get_settings() -> Settings:
    return Settings.from_env()
