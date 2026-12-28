"""Abu Ali AI — Saudi VAT tax-cycle module.

Collect (ERP/FATOORA/bank) -> calculate -> audit -> report -> human
approval -> manual ZATCA portal filing -> archive. See docs/ in the repo.
"""

from .engine import EngineConfig, TaxCalculation, calculate_tax_period
from .models import (
    Classification,
    Direction,
    DocType,
    Finding,
    Invoice,
    ReturnStatus,
    Severity,
)
from .validation import is_valid_sa_vat_number, validate_sa_vat_number
from .adapters import create_erp_adapter
from .workflow import InvalidTransitionError, TaxReturnWorkflow

__version__ = "0.1.0"

__all__ = [
    "EngineConfig",
    "TaxCalculation",
    "calculate_tax_period",
    "Classification",
    "Direction",
    "DocType",
    "Finding",
    "Invoice",
    "ReturnStatus",
    "Severity",
    "is_valid_sa_vat_number",
    "validate_sa_vat_number",
    "InvalidTransitionError",
    "TaxReturnWorkflow",
    "create_erp_adapter",
    "__version__",
]
