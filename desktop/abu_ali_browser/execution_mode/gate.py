"""Execution gate: kill switch + preview + permission + ticket, in order.

A state-changing action executes only when ALL hold:
  1. kill switch is off for the action/host,
  2. preview.allowed (page is not a human-only wall; host allowlisted),
  3. permission engine ALLOWs (grant covers action+host),
  4. a valid single-use ticket bound to this plan_hash exists (consumed here).
Read-only actions need (1) and (2) and policy allowance only.
"""
from __future__ import annotations

from ..automation_engine.plans import ActionPlan
from ..automation_engine.preview import Preview
from ..permissions.engine import PermissionEngine
from ..permissions.kill_switch import KillSwitch
from ..permissions.models import ALLOW, DENY, NEEDS_APPROVAL, AuthorizationResult
from ..permissions.tickets import TicketStore
from ..security.policy import host_of


class ExecutionGate:
    def __init__(self, permissions: PermissionEngine | None = None,
                 kill_switch: KillSwitch | None = None,
                 tickets: TicketStore | None = None):
        self.permissions = permissions or PermissionEngine()
        self.kill_switch = kill_switch or KillSwitch()
        self.tickets = tickets or TicketStore()

    def authorize(self, plan: ActionPlan, preview: Preview, ticket_id: str = "") -> AuthorizationResult:
        host = host_of(plan.target_url)
        if self.kill_switch.is_blocked(plan.kind, host):
            return AuthorizationResult(DENY, ["Kill switch is active; execution stopped"])
        if not preview.allowed:
            return AuthorizationResult(DENY, list(preview.risks) or ["Preview did not allow execution"])
        perm = self.permissions.check(plan.kind, plan.target_url)
        if perm.decision == DENY:
            return perm
        if not plan.state_changing:
            return AuthorizationResult(ALLOW, ["Read-only action authorized"])
        if perm.decision != ALLOW:
            return AuthorizationResult(
                NEEDS_APPROVAL,
                perm.reasons + ["A permission grant for this action/host is required"])
        if not self.tickets.peek(ticket_id, plan.plan_hash()):
            return AuthorizationResult(
                NEEDS_APPROVAL,
                ["A valid, unexpired, single-use approval ticket bound to this plan is required"])
        if not self.tickets.consume(ticket_id, plan.plan_hash()):
            return AuthorizationResult(DENY, ["Ticket consumption failed (already used or expired)"])
        return AuthorizationResult(ALLOW, ["Gate authorized; ticket consumed"])
