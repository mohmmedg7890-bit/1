"""Navigation policy: host allowlist evaluated before any page load."""
from __future__ import annotations
import os
from urllib.parse import urlparse

_DEFAULT_HOSTS = {"zatca.gov.sa", "www.zatca.gov.sa", "portal.ztc.gov.sa", "gov.sa"}
_DEFAULT_SUFFIXES = (".gov.sa",)


class NavigationPolicy:
    def __init__(self, allowed_hosts: set | None = None, allow_any_gov_sa: bool = True):
        extra = set(os.environ.get("ABU_ALI_BROWSER_ALLOWED_HOSTS", "").split(",")) - {""}
        self.allowed_hosts = set(allowed_hosts or set()) | extra | _DEFAULT_HOSTS
        self.allow_any_gov_sa = allow_any_gov_sa

    def allows(self, url: str) -> bool:
        try:
            parsed = urlparse(str(url))
        except Exception:
            return False
        if parsed.scheme not in ("http", "https"):
            return False
        host = (parsed.hostname or "").lower()
        if not host:
            return False
        if host in self.allowed_hosts:
            return True
        if self.allow_any_gov_sa and host.endswith(_DEFAULT_SUFFIXES):
            return True
        return False

    def assert_allowed(self, url: str) -> None:
        if not self.allows(url):
            raise PermissionError(f"Navigation blocked by policy (host not allowlisted): {url}")
