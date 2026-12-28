"""Money primitives: Decimal-only server arithmetic (spec rule 3).

Floats are rejected at the boundary — binary floating point must never
enter financial calculations. Amounts cross APIs as decimal strings.
"""
from __future__ import annotations
from decimal import Decimal, ROUND_HALF_UP

CENT = Decimal("0.01")
ZERO = Decimal("0.00")


def money(value) -> Decimal:
    """Coerce int/str/Decimal to a 2dp Decimal. Floats raise TypeError."""
    if isinstance(value, float):
        raise TypeError("float money is forbidden; pass str/int/Decimal")
    if isinstance(value, Decimal):
        d = value
    elif value is None or value == "":
        d = ZERO
    else:
        d = Decimal(str(value).replace(",", "").replace("٬", "").strip())
    return d.quantize(CENT, rounding=ROUND_HALF_UP)


def parse_money_input(value, field: str = "amount") -> Decimal:
    try:
        return money(value)
    except Exception as exc:
        raise ValueError(f"Invalid money value for {field}: {value!r}") from exc


def allocate(amount, weights: list[int]) -> list[Decimal]:
    """Split `amount` by integer weights with largest-remainder to the cent,
    so the parts always sum exactly to the total (no lost halalas)."""
    total = money(amount)
    if not weights or any(w < 0 for w in weights) or sum(weights) == 0:
        raise ValueError("weights must be non-negative with a positive sum")
    cents = int((total * 100).to_integral_value(rounding=ROUND_HALF_UP))
    wsum = sum(weights)
    parts, remainders = [], []
    for i, w in enumerate(weights):
        exact_num = cents * w
        parts.append(exact_num // wsum)
        remainders.append((exact_num % wsum, i))
    leftover = cents - sum(parts)
    for _, i in sorted(remainders, reverse=True)[:leftover]:
        parts[i] += 1
    return [Decimal(p).scaleb(-2).quantize(CENT) for p in parts]


def format_money(amount, currency: str = "SAR", locale: str = "ar-SA") -> str:
    """Display formatting only (never used for arithmetic)."""
    value = money(amount)
    grouped = f"{value:,.2f}"
    if locale.startswith("ar"):
        # Arabic-Indic grouping separator rendering; digits stay Latin for
        # machine readability in financial documents.
        return f"{grouped} {currency}"
    return f"{currency} {grouped}"
