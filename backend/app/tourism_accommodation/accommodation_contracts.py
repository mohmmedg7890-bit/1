"""Accommodation contracts registry (links stays to facilities)."""
from __future__ import annotations

from ..core.errors import NotFoundError
from .models import AccommodationContract


class AccommodationContracts:
    def __init__(self):
        self.contracts: dict[tuple[str, str], AccommodationContract] = {}

    def register(self, contract: AccommodationContract) -> AccommodationContract:
        self.contracts[(contract.tenant_id, contract.id)] = contract
        return contract

    def get(self, tenant_id: str, contract_id: str) -> AccommodationContract:
        contract = self.contracts.get((str(tenant_id), str(contract_id)))
        if contract is None:
            raise NotFoundError(f"Accommodation contract not found: {contract_id}")
        return contract

    def nights_for_facility(self, tenant_id: str, facility_id: str) -> int:
        return sum(c.nights for c in self.contracts.values()
                   if c.tenant_id == str(tenant_id) and c.facility_id == str(facility_id))
