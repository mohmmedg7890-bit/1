"""Desktop app configuration from the environment."""
from __future__ import annotations

import os
from dataclasses import dataclass

from ..browser_core.profiles import ProfileManager
from ..security.policy import NavigationPolicy


@dataclass
class AppConfig:
    profiles: ProfileManager
    policy: NavigationPolicy
    bridge_host: str = "127.0.0.1"
    bridge_port: int = 8765
    token: str = ""

    @classmethod
    def from_env(cls) -> "AppConfig":
        port_raw = os.environ.get("ABU_ALI_BROWSER_PORT", "8765")
        try:
            port = int(port_raw)
        except ValueError:
            port = 8765
        return cls(
            profiles=ProfileManager(),
            policy=NavigationPolicy(),
            bridge_host="127.0.0.1",
            bridge_port=port,
            token=os.environ.get("ABU_ALI_BROWSER_TOKEN", ""),
        )
