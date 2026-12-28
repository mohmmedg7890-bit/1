"""Navigation policy: host allowlist + SSRF-style IP literal guards.

A URL is navigable only when its scheme is http/https, its host is
allowlisted (or an official *.gov.sa suffix when enabled), and it is
not a private/link-local/loopback IP literal unless explicitly allowed.
"""
from __future__ import annotations

import ipaddress
import os
from urllib.parse import urlparse

_DEFAULT_HOSTS = {"zatca.gov.sa", "www.zatca.gov.sa"}
_DEFAULT_SUFFIXES = (".gov.sa",)


class NavigationBlocked(PermissionError):
    pass


def host_of(url: str) -> str:
    try:
        return (urlparse(str(url)).hostname or "").lower()
    except Exception:
        return ""


def _is_private_ip_literal(host: str) -> bool:
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False
    return ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved


class NavigationPolicy:
    def __init__(self, allowed_hosts: set | None = None, allow_gov_suffix: bool = True,
                 allow_private_ip_hosts: bool = False):
        extra = set(os.environ.get("ABU_ALI_BROWSER_ALLOWED_HOSTS", "").split(",")) - {""}
        self.allowed_hosts = {h.lower() for h in (allowed_hosts or set())} | extra | _DEFAULT_HOSTS
        self.allow_gov_suffix = allow_gov_suffix
        self.allow_private_ip_hosts = allow_private_ip_hosts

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
        if _is_private_ip_literal(host) and not self.allow_private_ip_hosts and host not in self.allowed_hosts:
            return False
        if host in self.allowed_hosts:
            return True
        if self.allow_gov_suffix and host.endswith(_DEFAULT_SUFFIXES):
            return True
        return False

    def assert_allowed(self, url: str) -> None:
        if not self.allows(url):
            raise NavigationBlocked(f"Navigation blocked by policy: {url}")
