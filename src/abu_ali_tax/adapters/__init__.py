"""Live ERP adapters (Phase 1 sources).

Factory::

    from abu_ali_tax.adapters import create_erp_adapter
    adapter = create_erp_adapter("quickbooks")   # reads env vars
    adapter = create_erp_adapter("sap", transport=my_transport)  # tests/proxies

Names: ``quickbooks``/``qbo``, ``odoo``, ``sap``/``s4hana``, ``rest``/``generic``.
Every adapter returns the same ``list[Invoice]`` and implements the
``InvoiceSource`` protocol from :mod:`abu_ali_tax.ingest`.
"""

from __future__ import annotations

from .base import (
    AdapterConfigError, AdapterRequestError, HttpTransport, UrllibTransport,
)
from .generic import GenericRestAdapter
from .odoo import OdooAdapter
from .quickbooks import QuickBooksAdapter
from .sap import SapMapping, SapODataAdapter

_ALIASES = {
    "quickbooks": "quickbooks", "qbo": "quickbooks",
    "odoo": "odoo",
    "sap": "sap", "s4hana": "sap", "s/4hana": "sap",
    "rest": "generic", "generic": "generic", "generic_rest": "generic",
}

_CLASSES = {
    "quickbooks": QuickBooksAdapter,
    "odoo": OdooAdapter,
    "sap": SapODataAdapter,
    "generic": GenericRestAdapter,
}


def create_erp_adapter(name: str, transport: HttpTransport | None = None, **overrides):
    """Build an adapter by name, reading credentials from the environment.

    Extra keyword arguments are forwarded to the adapter constructor
    (e.g. ``mapping=...`` for SAP, ``items_path=...`` for generic REST),
    except ``transport`` which also enables offline fake transports.
    """
    key = _ALIASES.get(str(name).strip().lower())
    if key is None:
        raise AdapterConfigError(
            f"Unknown ERP adapter {name!r}. Known: {sorted(_ALIASES)}. "
            "For CSV/JSON exports use CsvInvoiceSource/JsonInvoiceSource.")
    cls = _CLASSES[key]
    try:
        return cls.from_env(transport=transport, **overrides)
    except TypeError:
        # Adapter's from_env does not accept a given override (e.g.
        # SapODataAdapter.from_env accepts mapping only): fall back to
        # explicit construction so overrides like base_url also work.
        return cls(transport=transport, **overrides)


__all__ = [
    "AdapterConfigError",
    "AdapterRequestError",
    "HttpTransport",
    "UrllibTransport",
    "GenericRestAdapter",
    "OdooAdapter",
    "QuickBooksAdapter",
    "SapMapping",
    "SapODataAdapter",
    "create_erp_adapter",
]
