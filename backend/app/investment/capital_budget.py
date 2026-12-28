"""Capital budgeting: rank competing projects by NPV / profitability index."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import money
from .returns import irr, npv


def rank_projects(projects: list[dict], discount_rate_pct) -> list[dict]:
    rows = []
    for project in projects or []:
        initial = money(project.get("initial", 0))
        flows = project.get("cashflows", [])
        value = npv(discount_rate_pct, flows, initial)
        pi = None
        if initial:
            pi = round(float(money(value + initial) / initial), 4)
        rows.append({"name": project.get("name", ""), "initial": str(initial),
                     "npv": str(value), "profitability_index": pi,
                     "irr_pct": irr(flows, initial), "accept": value > 0})
    return sorted(rows, key=lambda r: Decimal(r["npv"]), reverse=True)
