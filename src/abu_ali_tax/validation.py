"""Saudi VAT registration number (الرقم الضريبي) format validation.

Official rule (ZATCA e-invoicing business rule BR-KSA-40 / BR-KSA-44):
the VAT registration number is **15 digits, first and last digit ``3``**
(``3XXXXXXXXXXXXX3``).

Important, deliberately documented limitation: there is **no officially
published check-digit algorithm** for this number, so this module performs a
*format* check only. A well-formed number can still be unassigned — actual
registration status must be confirmed via ZATCA's taxpayer lookup
(``zatca.gov.sa``) before claiming input VAT. Do not treat ``is_valid``
here as proof of registration.

References:
- https://zatca.gov.sa (taxpayer/VAT-number lookup, التحقق من التسجيل الضريبي)
- ZATCA Electronic Invoice XML Implementation Standard, rules BR-KSA-40/44.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# Arabic-Indic (٠-٩) and Persian (۰-۹) digits -> Latin digits. Arabic forms
# are typed into ERP/spreadsheet fields surprisingly often and fail naive
# ASCII checks, so we normalize them instead of rejecting the document.
_DIGIT_TRANSLATION = str.maketrans(
    "٠١٢٣٤٥٦٧٨٩" "۰۱۲۳۴۵۶۷۸۹",
    "0123456789" "0123456789",
)


def normalize_sa_vat_number(raw) -> str | None:
    """Strip separators/direction marks and normalize Arabic-Indic digits."""
    if raw is None:
        return None
    text = str(raw).translate(_DIGIT_TRANSLATION)
    text = text.replace("\u200e", "").replace("\u200f", "")  # LRM / RLM
    text = "".join(ch for ch in text if ch not in (" ", "-", "\t", "\u00a0"))
    return text or None


@dataclass(frozen=True)
class VatValidation:
    valid: bool
    normalized: str | None
    errors: tuple[str, ...] = field(default_factory=tuple)
    # Always True: this checks the official *format* only (see module docstring).
    format_only: bool = True

    def to_dict(self) -> dict:
        return {
            "valid": self.valid,
            "normalized": self.normalized,
            "errors": list(self.errors),
            "format_only_official_rule": self.format_only,
        }


def validate_sa_vat_number(raw) -> VatValidation:
    normalized = normalize_sa_vat_number(raw)
    if normalized is None:
        return VatValidation(False, None, ("missing: VAT number is empty",))
    errors: list[str] = []
    if not normalized.isdigit():
        errors.append("non-numeric: VAT number must contain digits only")
    if len(normalized) != 15:
        errors.append(f"length: expected 15 digits, got {len(normalized)}")
    if normalized and (normalized[0] != "3" or normalized[-1] != "3"):
        errors.append("pattern: Saudi VAT number must start and end with 3 (3XXXXXXXXXXXXX3)")
    return VatValidation(not errors, normalized, tuple(errors))


def is_valid_sa_vat_number(raw) -> bool:
    return validate_sa_vat_number(raw).valid
