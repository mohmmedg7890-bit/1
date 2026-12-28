"""Approval tickets: single-use, expiring, bound to a plan snapshot hash."""
from __future__ import annotations

import time

from .models import Ticket


class TicketStore:
    def __init__(self):
        self.tickets: dict[str, Ticket] = {}

    def issue(self, plan_hash: str, approver: str, ttl_seconds: float = 300) -> Ticket:
        ticket = Ticket(plan_hash=plan_hash, approver=approver,
                        expires_at=time.time() + ttl_seconds)
        self.tickets[ticket.id] = ticket
        return ticket

    def peek(self, ticket_id: str, plan_hash: str) -> bool:
        ticket = self.tickets.get(str(ticket_id or ""))
        return bool(ticket and ticket.is_usable(plan_hash))

    def consume(self, ticket_id: str, plan_hash: str) -> bool:
        ticket = self.tickets.get(str(ticket_id or ""))
        if ticket is None or not ticket.is_usable(plan_hash):
            return False
        ticket.used = True
        return True

    def revoke(self, ticket_id: str) -> bool:
        ticket = self.tickets.get(str(ticket_id or ""))
        if ticket is None:
            return False
        ticket.used = True
        return True
