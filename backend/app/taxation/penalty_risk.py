"""Penalty-risk signals — advisory flags only, never legal conclusions."""
from __future__ import annotations


def risk_signals(calc, as_of=None, due_date=None) -> list[dict]:
    signals = []
    errors = getattr(calc, "errors", [])
    if errors:
        signals.append({"level": "high", "code": "OPEN_ERRORS",
                        "message": f"{len(errors)} blocking finding(s) open at review time."})
    warnings = getattr(calc, "warnings", [])
    if warnings:
        signals.append({"level": "medium", "code": "OPEN_WARNINGS",
                        "message": f"{len(warnings)} warning(s) need reviewer attention."})
    net = getattr(calc, "net_vat_due", None)
    if due_date and as_of and str(as_of) > str(due_date) and net is not None and net > 0:
        signals.append({"level": "high", "code": "OVERDUE_UNPAID",
                        "message": "Amount due remained outstanding past the recorded due date."})
    return signals or [{"level": "low", "code": "NO_SIGNALS",
                        "message": "No advisory risk signals from supplied data (does not prove compliance)."}]
