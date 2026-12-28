"""Taxpayer scope separation: legal entity vs establishment vs tax group
(spec rule 2: a branch does not automatically have its own VAT number)."""
from __future__ import annotations
from dataclasses import dataclass, field

from ..core.errors import ValidationAppError
from ..core.ids import new_id


@dataclass
class LegalEntity:
    name: str
    cr_number: str = ""
    id: str = field(default_factory=lambda: new_id("legal"))


@dataclass
class Establishment:
    legal_entity_id: str
    name: str
    tax_registration_id: str = ""   # may be empty: establishments may share the entity registration
    id: str = field(default_factory=lambda: new_id("est"))


@dataclass
class TaxGroup:
    legal_entity_id: str
    group_vat_number: str
    member_entity_ids: list = field(default_factory=list)
    id: str = field(default_factory=lambda: new_id("taxgroup"))

    def __post_init__(self):
        if not self.group_vat_number:
            raise ValidationAppError("Tax group requires the group's own VAT registration number")
        if len(set(self.member_entity_ids)) != len(self.member_entity_ids):
            raise ValidationAppError("Duplicate members in tax group")


def vat_number_for(group: TaxGroup | None, establishment: Establishment, entity_vat: str = "") -> str:
    """Group members quote the GROUP number on invoices (never their own)."""
    if group is not None and establishment.legal_entity_id in group.member_entity_ids:
        return group.group_vat_number
    return entity_vat
