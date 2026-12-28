"""FATOORA onboarding state machine: CSR -> compliance CSID -> production CSID."""
from __future__ import annotations
from dataclasses import dataclass, field

from ...core.errors import InvalidTransitionError
from ...core.ids import new_id
from ...core.state_machine import StateMachine

_MACHINE = StateMachine({
    "pending_csr": {"compliance_approved"},
    "compliance_approved": {"production_ready"},
    "production_ready": set(),
    "suspended": {"pending_csr"},
}, initial="pending_csr")


@dataclass
class OnboardingState:
    tenant_id: str
    vat_number: str = ""
    csr_ref: str = ""
    compliance_csid_ref: str = ""
    production_csid_ref: str = ""
    status: str = "pending_csr"
    id: str = field(default_factory=lambda: new_id("onboard"))


def advance(state: OnboardingState, target: str, **refs) -> OnboardingState:
    for key, value in refs.items():
        if value:
            setattr(state, key, value)
    _MACHINE.move(state, target, field="status")
    return state


def can_clear(state: OnboardingState) -> bool:
    return state.status == "production_ready" and bool(state.production_csid_ref)


def can_report(state: OnboardingState) -> bool:
    return state.status in ("compliance_approved", "production_ready")
