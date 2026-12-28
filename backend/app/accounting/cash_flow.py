"""Cash-flow statement (delta/indirect method from two trial balances).

Classification by account-code ranges is a documented simplification for
the MVP; configure ranges per tenant chart before relying on it."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import ZERO, money


def _delta(opening: dict, closing: dict, prefix: str, sign: int = 1) -> Decimal:
    keys = set(opening) | set(closing)
    return money(sign * sum((money(closing.get(k, 0)) - money(opening.get(k, 0)))
                             for k in keys if k.startswith(prefix)))


def build(opening_accounts: dict, closing_accounts: dict, net_income, depreciation: Decimal = ZERO) -> dict:
    opening = {k: money(v) for k, v in (opening_accounts or {}).items()}
    closing = {k: money(v) for k, v in (closing_accounts or {}).items()}
    # Working-capital style deltas on non-cash current accounts (12xx/13xx assets, 2xxx liab.)
    receivables_delta = _delta(opening, closing, "12")
    inventory_delta = _delta(opening, closing, "13")
    payables_delta = -_delta(opening, closing, "2")
    operating = money(money(net_income) + money(depreciation)
                      - receivables_delta - inventory_delta + payables_delta)
    investing = money(-_delta(opening, closing, "15") - _delta(opening, closing, "150"))
    # fixed-asset purchases show up as growth in 15xx gross accounts (150x)
    investing = money(sum((-(money(closing.get(k, 0)) - money(opening.get(k, 0)))
                           for k in set(opening) | set(closing) if k.startswith("150")), ZERO))
    financing = money(-_delta(opening, closing, "2") - payables_delta)  # non-trade liabilities movement (approx)
    financing = money(sum((-(money(closing.get(k, 0)) - money(opening.get(k, 0)))
                           for k in set(opening) | set(closing) if k.startswith("23")), ZERO) \
                      + sum((-(money(closing.get(k, 0)) - money(opening.get(k, 0)))
                             for k in set(opening) | set(closing) if k.startswith("3")), ZERO))
    cash_delta = money(operating + investing + financing)
    return {"operating": operating, "investing": investing, "financing": financing,
            "net_cash_change_modelled": cash_delta,
            "note": "Delta method (simplified MVP); verify against real bank movements before issuing statements."}
