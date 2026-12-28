"""NPV, IRR (bisection), and payback — deterministic financial maths."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import ZERO, money


def npv(rate_pct: Decimal, cashflows: list, initial: Decimal = ZERO) -> Decimal:
    rate = Decimal(str(rate_pct)) / Decimal("100")
    total = money(-money(initial))
    for i, cf in enumerate(cashflows or [], start=1):
        total = money(total + money(cf) / ((Decimal("1") + rate) ** i))
    return total


def irr(cashflows: list, initial: Decimal, lo: float = -0.9, hi: float = 10.0, tol: float = 1e-7) -> float | None:
    """Bisection IRR. Returns None when no sign change brackets a root
    (e.g. all-positive flows) instead of fabricating a rate."""
    flows = [-float(money(initial))] + [float(money(c)) for c in cashflows or []]

    def value(r: float) -> float:
        return sum(cf / ((1 + r) ** i) for i, cf in enumerate(flows))

    flo, fhi = value(lo), value(hi)
    if flo == 0:
        return round(lo * 100, 4)
    if flo * fhi > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        fm = value(mid)
        if abs(fm) < tol or (hi - lo) < 1e-10:
            return round(mid * 100, 4)
        if flo * fm <= 0:
            hi, fhi = mid, fm
        else:
            lo, flo = mid, fm
    return round(((lo + hi) / 2) * 100, 4)


def payback(cashflows: list, initial: Decimal, discounted_rate_pct: Decimal | None = None) -> float | None:
    remaining = money(initial)
    rate = (Decimal("1") + Decimal(str(discounted_rate_pct)) / Decimal("100")) if discounted_rate_pct else Decimal("1")
    for i, cf in enumerate(cashflows or [], start=1):
        adjusted = money(money(cf) / (rate ** i))
        if adjusted >= remaining:
            if adjusted == 0:
                return float(i)
            fraction = float(remaining / adjusted)
            return round((i - 1) + fraction, 4)
        remaining = money(remaining - adjusted)
    return None
