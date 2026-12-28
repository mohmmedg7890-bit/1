"""Document classification from filename + extracted text signals."""
from __future__ import annotations


def classify(filename: str, text: str = "") -> str:
    haystack = f"{filename} {text[:4000]}".lower()
    signals = [
        ("bank_statement", ("bank statement", "كشف حساب", "statement of account")),
        ("invoice", ("invoice", "فاتورة", "tax invoice")),
        ("receipt", ("receipt", "إيصال")),
        ("contract", ("agreement", "contract", "عقد", "اتفاقية")),
        ("payroll", ("payslip", "مسير رواتب", "salary statement")),
    ]
    for label, keywords in signals:
        if any(k in haystack for k in keywords):
            return label
    return "other"
