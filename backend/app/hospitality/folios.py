"""Guest folios: charge accumulation, splitting and billing handoff."""
from __future__ import annotations
from decimal import Decimal

from ..core.money import ZERO, money
from .models import FolioCharge


class FolioService:
    def __init__(self):
        self.charges: dict[tuple[str, str], list[FolioCharge]] = {}  # (tenant,res_id) -> charges
        self._seen_keys: set[tuple[str, str]] = set()

    def add_charge(self, tenant_id: str, reservation, description: str, amount,
                   charge_date=None, kind: str = "extra", idempotency_key: str = "") -> FolioCharge:
        if idempotency_key:
            dedup_key = (str(tenant_id), idempotency_key)
            if dedup_key in self._seen_keys:
                existing = next(c for c in self.charges.get((str(tenant_id), reservation.id), [])
                                if c.idempotency_key == idempotency_key)
                return existing
            self._seen_keys.add(dedup_key)
        charge = FolioCharge(reservation_id=reservation.id, description=description,
                             amount=money(amount), charge_date=charge_date, kind=kind,
                             idempotency_key=idempotency_key)
        self.charges.setdefault((str(tenant_id), reservation.id), []).append(charge)
        return charge

    def has_idempotency_key(self, tenant_id: str, key: str) -> bool:
        return (str(tenant_id), str(key)) in self._seen_keys

    def folio(self, tenant_id: str, reservation) -> dict:
        charges = list(self.charges.get((str(tenant_id), reservation.id), []))
        room = money(reservation.room_total)
        extras = money(sum((c.amount for c in charges), ZERO))
        return {"reservation_id": reservation.id, "room_charges": room,
                "extra_charges": extras, "total": money(room + extras),
                "charges": [{"id": c.id, "description": c.description, "amount": str(c.amount),
                             "kind": c.kind, "date": str(c.charge_date) if c.charge_date else None}
                            for c in charges]}

    def split_by_kind(self, tenant_id: str, reservation) -> dict[str, Decimal]:
        grouped: dict[str, Decimal] = {"room": money(reservation.room_total)}
        for charge in self.charges.get((str(tenant_id), reservation.id), []):
            grouped[charge.kind] = money(grouped.get(charge.kind, ZERO) + charge.amount)
        return grouped
