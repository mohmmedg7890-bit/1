"""Content-addressed local storage with tenant-scoped keys.

Production deployments should point this at object storage (S3/MinIO);
the key layout and hash verification stay identical."""
from __future__ import annotations
import hashlib
import os
from pathlib import Path

from ..core.errors import NotFoundError


class DocumentStorage:
    def __init__(self, base_dir: str | None = None):
        self.base = Path(base_dir or os.environ.get("ABU_ALI_DOC_ROOT", ".abu_ali_docs"))
        self.base.mkdir(parents=True, exist_ok=True)

    def _path(self, tenant_id: str, sha256: str) -> Path:
        return self.base / str(tenant_id) / sha256[:2] / sha256

    def put(self, tenant_id: str, data: bytes) -> str:
        digest = hashlib.sha256(data).hexdigest()
        path = self._path(tenant_id, digest)
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            path.write_bytes(data)
        return digest

    def get(self, tenant_id: str, sha256: str) -> bytes:
        path = self._path(str(tenant_id), str(sha256))
        if not path.exists():
            raise NotFoundError(f"Document blob not found: {sha256}")
        return path.read_bytes()

    def verify(self, tenant_id: str, sha256: str) -> bool:
        data = self.get(tenant_id, sha256)
        return hashlib.sha256(data).hexdigest() == sha256
