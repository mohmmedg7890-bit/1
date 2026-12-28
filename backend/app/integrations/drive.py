"""Cloud drive boundary: metadata + download references only."""
from __future__ import annotations

from .contracts import ConnectorConfig


class DriveConnector:
    name = "google_drive"
    config = ConnectorConfig(name="google_drive", required_env=["GOOGLE_DRIVE_TOKEN"])

    def __init__(self, transport=None):
        self.transport = transport

    def list_files(self, folder_ref: str = "") -> list[dict]:
        self.config.require_credentials()
        if self.transport is None:
            from ..core.errors import ConfigurationError
            raise ConfigurationError("Drive connector has no transport configured")
        raw = self.transport({"folder": folder_ref})
        return [{"external_id": str(f.get("id", "")), "name": f.get("name", ""),
                 "mime": f.get("mimeType", ""), "size": f.get("size", 0)} for f in raw or []]
