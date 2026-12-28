"""Food & beverage outlets: POS-style orders feeding the folio."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import ZERO, money


def order_total(lines: list[dict], vat_rate: Decimal = Decimal("0.15")) -> dict:
    """lines: {item, qty, unit_price, tax_treatment?}. F&B is typically
    taxable standard — treatment remains explicit per line."""
    net = ZERO
    vat = ZERO
    for line in lines or []:
        amount = money(Decimal(str(line.get("qty", 1))) * money(line.get("unit_price", 0)))
        net = money(net + amount)
        if str(line.get("tax_treatment", "taxable")) == "taxable":
            vat = money(vat + money(amount * vat_rate))
    return {"net": net, "vat": vat, "total": money(net + vat)}
