"""Payroll computation from explicit components (no invented statutory rates).

Statutory deductions (GOSI, tax, etc.) are parameters supplied from the
currently approved rules — never hardcoded here."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import ZERO, money


def hourly_rate(monthly_basic, working_days: int = 22, hours_per_day: int = 8) -> Decimal:
    divisor = Decimal(working_days * hours_per_day)
    if divisor == 0:
        raise ValueError("working days/hours must be positive")
    return money(money(monthly_basic) / divisor)


def compute_pay(employee, *, overtime_hours=0, overtime_multiplier: Decimal = Decimal("1.5"),
                deductions: dict | None = None, working_days: int = 22) -> dict:
    basic = money(employee.basic_salary)
    allowances = money(employee.allowances)
    rate = hourly_rate(basic, working_days)
    overtime_pay = money(rate * Decimal(str(overtime_hours)) * Decimal(str(overtime_multiplier)))
    gross = money(basic + allowances + overtime_pay)
    total_deductions = money(sum((money(v) for v in (deductions or {}).values()), ZERO))
    return {"employee": employee.name, "basic": basic, "allowances": allowances,
            "overtime_hours": str(overtime_hours), "overtime_pay": overtime_pay,
            "gross": gross, "deductions": total_deductions,
            "deduction_detail": {k: str(money(v)) for k, v in (deductions or {}).items()},
            "net": money(gross - total_deductions),
            "note": "Deduction rates must come from currently approved rules; verify before running payroll."}
