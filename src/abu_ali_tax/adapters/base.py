"""Shared transport/config plumbing for live ERP adapters (Phase 1).

Design rules:
- **Stdlib only** (``urllib``): no vendor SDK dependency is forced on
  users; each adapter talks plain HTTPS/JSON to the vendor's public API.
- **Credentials only from the environment** (or explicit constructor
  arguments in tests): never hardcoded, never logged, never put in URLs
  where avoidable. Missing credentials fail loudly with
  :class:`AdapterConfigError` — an adapter must never silently return
  zero invoices and look like "no sales this period".
- **Transport is injectable**: tests (and users behind proxies) can pass
  any object implementing :class:`HttpTransport`. This is also what makes
  the adapters unit-testable offline with realistic vendor payloads.
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any, Protocol

from ..models import Invoice


class AdapterConfigError(RuntimeError):
    """Required configuration (usually an env var) is missing."""


class AdapterRequestError(RuntimeError):
    """The vendor API call failed (HTTP error, transport error, bad payload)."""

    def __init__(self, message: str, status: int | None = None, body: str = ""):
        super().__init__(message)
        self.status = status
        self.body = body[:500]  # snippets only; callers must not add secrets


class HttpTransport(Protocol):
    """Minimal JSON-over-HTTPS contract used by every adapter."""

    def request_json(self, method: str, url: str, headers: dict | None = None,
                     json_body: dict | None = None) -> tuple[int, Any]: ...


class UrllibTransport:
    """Default transport backed by :mod:`urllib` (real HTTPS calls)."""

    def __init__(self, timeout: float = 30.0):
        self.timeout = timeout

    def request_json(self, method: str, url: str, headers: dict | None = None,
                     json_body: dict | None = None) -> tuple[int, Any]:
        data = json.dumps(json_body).encode("utf-8") if json_body is not None else None
        req_headers = {"Accept": "application/json", **(headers or {})}
        if data is not None:
            req_headers["Content-Type"] = "application/json"
        request = urllib.request.Request(url, data=data, headers=req_headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                return resp.status, (json.loads(raw) if raw.strip() else {})
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
            raise AdapterRequestError(
                f"{method} {url} failed with HTTP {exc.code}", status=exc.code, body=body) from exc
        except urllib.error.URLError as exc:
            raise AdapterRequestError(f"{method} {url} transport error: {exc.reason}") from exc
        except (ValueError, json.JSONDecodeError) as exc:
            raise AdapterRequestError(f"{method} {url} returned invalid JSON: {exc}") from exc


def require_env(name: str, purpose: str = "") -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        hint = f" ({purpose})" if purpose else ""
        raise AdapterConfigError(
            f"Missing required environment variable {name}{hint}. "
            "Set it in the environment/secret store — never hardcode credentials.")
    return value


def env_or(name: str, default: str = "") -> str:
    return os.environ.get(name, "").strip() or default


def get_nested(payload: Any, path: str | None, default: Any = None) -> Any:
    """Fetch ``payload['a']['b'][0]['c']`` via a dotted path ('' returns payload)."""
    if not path:
        return payload
    current = payload
    for part in str(path).split("."):
        if isinstance(current, dict) and part in current:
            current = current[part]
        elif isinstance(current, (list, tuple)) and part.isdigit() and int(part) < len(current):
            current = current[int(part)]
        else:
            return default
    return current


def first_nested(payload: Any, paths: Any, default: Any = None) -> Any:
    """First non-None value among several candidate dotted paths."""
    for path in paths:
        value = get_nested(payload, path, default=None)
        if value is not None:
            return value
    return default


def parse_money(value: Any, field: str = "amount") -> Decimal:
    if value is None or value == "":
        return Decimal("0")
    if isinstance(value, Decimal):
        return value
    text = str(value).replace(",", "").replace("٬", "").replace("SAR", "").replace("ر.س", "").strip()
    try:
        return Decimal(text)
    except InvalidOperation as exc:
        raise AdapterRequestError(f"Cannot parse {field} value {value!r} as a decimal amount") from exc


_MS_DATE_RE = re.compile(r"^/Date\((-?\d+)(?:[+-]\d{4})?\)/$")  # OData V2 /Date(ms)/


def parse_flexible_date(value: Any, field: str = "date") -> date:
    """Accept ``YYYY-MM-DD``, ISO datetimes (``Z``/offset), and OData V2 ms dates."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    match = _MS_DATE_RE.match(text)
    if match:
        return datetime.utcfromtimestamp(int(match.group(1)) / 1000).date()
    try:
        return date.fromisoformat(text[:10]) if len(text) == 10 else \
            datetime.fromisoformat(text.replace("Z", "+00:00")).date()
    except ValueError as exc:
        raise AdapterRequestError(f"Cannot parse {field} value {value!r} as a date") from exc


def find_key_case_insensitive(payload: Any, key_fragments: tuple[str, ...]) -> Any:
    """Return the first value whose key contains any fragment (shallow scan).

    Used for optional fields vendors expose inconsistently (e.g. a VAT
    number present only in some localizations) — never for amounts.
    """
    if not isinstance(payload, dict):
        return None
    wanted = tuple(f.lower() for f in key_fragments)
    for key, value in payload.items():
        lowered = str(key).lower()
        if any(fragment in lowered for fragment in wanted) and value not in (None, ""):
            return value
    return None


class BaseErpAdapter:
    """Common behaviour: transport injection + JSON request helpers."""

    source_name = "base"

    def __init__(self, transport: HttpTransport | None = None):
        self.transport = transport or UrllibTransport()

    def fetch_invoices(self, period_start: date, period_end: date) -> list[Invoice]:
        raise NotImplementedError

    def _request(self, method: str, url: str, headers: dict | None = None,
                 json_body: dict | None = None) -> Any:
        _status, payload = self.transport.request_json(method, url, headers, json_body)
        return payload

    def _get_json(self, url: str, headers: dict | None = None) -> Any:
        return self._request("GET", url, headers)

    def _post_json(self, url: str, headers: dict | None = None, json_body: dict | None = None) -> Any:
        return self._request("POST", url, headers, json_body)
