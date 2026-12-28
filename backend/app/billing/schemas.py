"""Billing contracts."""
from __future__ import annotations
from dataclasses import dataclass, field


@dataclass
class InvoiceLineInput:
    description: str
    quantity: str = "1"
    unit_price: str = "0"
    tax_treatment: str = "taxable"

    def validate(self) -> list[str]:
        errors = []
        if not self.description:
            errors.append("description required")
        try:
            if float(self.quantity) <= 0:
                errors.append("quantity must be positive")
        except (TypeError, ValueError):
            errors.append("quantity must be numeric")
        return errors


@dataclass
class InvoiceInput:
    tenant_id: str
    customer_name: str = ""
    lines: list = field(default_factory=list)

    def validate(self) -> list[str]:
        errors = []
        if not self.tenant_id:
            errors.append("tenant_id required")
        if not self.lines:
            errors.append("at least one line required")
        for line in self.lines:
            errors.extend(line.validate())
        return errors
