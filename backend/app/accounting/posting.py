"""Balanced, idempotent, immutable posting (spec rules 1 and 4).

Posted entries can never be edited or deleted — corrections happen only
through reversal entries (adjustments.py). Posting the same source_key
twice returns the original entry instead of double-posting."""
from __future__ import annotations

from ..core.errors import ConflictError, InvalidTransitionError, NotFoundError, ValidationAppError
from .models import JournalEntry


class PostingService:
    def __init__(self, periods=None):
        self.entries: dict[tuple[str, str], JournalEntry] = {}
        self.by_source: dict[tuple[str, str], JournalEntry] = {}
        self.periods = periods or []   # list[AccountingPeriod] for close enforcement

    def _assert_period_open(self, tenant_id: str, entry_date) -> None:
        for period in self.periods:
            if period.tenant_id != str(tenant_id):
                continue
            if period.period_start <= entry_date <= period.period_end and period.status == "closed":
                raise ConflictError(
                    f"Period {period.period_start}..{period.period_end} is closed; posting blocked",
                    "الفترة المحاسبية مغلقة والترحيل محظور")

    def create_draft(self, entry: JournalEntry) -> JournalEntry:
        if entry.source_key:
            existing = self.by_source.get((entry.tenant_id, entry.source_key))
            if existing is not None:
                return existing
        if not entry.is_balanced():
            raise ValidationAppError(
                f"Unbalanced journal: debits {entry.total_debit} != credits {entry.total_credit}",
                "القيد غير متوازن")
        self.entries[(entry.tenant_id, entry.id)] = entry
        if entry.source_key:
            self.by_source[(entry.tenant_id, entry.source_key)] = entry
        return entry

    def get(self, tenant_id: str, entry_id: str) -> JournalEntry:
        entry = self.entries.get((str(tenant_id), str(entry_id)))
        if entry is None:
            raise NotFoundError(f"Journal entry not found: {entry_id}")
        return entry

    def post(self, tenant_id: str, entry_id: str) -> JournalEntry:
        entry = self.get(tenant_id, entry_id)
        if entry.status == "posted":
            return entry  # idempotent re-post
        if entry.status != "draft":
            raise InvalidTransitionError(f"Cannot post entry in status {entry.status}")
        if not entry.is_balanced():
            raise ValidationAppError("Unbalanced journal cannot be posted", "القيد غير متوازن")
        self._assert_period_open(entry.tenant_id, entry.entry_date)
        entry.status = "posted"
        return entry

    def post_new(self, entry: JournalEntry) -> JournalEntry:
        """Atomic create+post with source-key idempotency."""
        if entry.source_key:
            existing = self.by_source.get((entry.tenant_id, entry.source_key))
            if existing is not None and existing.status == "posted":
                return existing
        self.create_draft(entry)
        return self.post(entry.tenant_id, entry.id)

    def assert_immutable(self, entry: JournalEntry) -> None:
        if entry.status in ("posted", "reversed"):
            raise ConflictError("Posted entries are immutable; use a reversal (adjustments.py)",
                                "القيود المرحّلة لا تُعدّل؛ التصحيح بعكس القيد")

    def posted_entries(self, tenant_id: str) -> list[JournalEntry]:
        return [e for (t, _), e in self.entries.items()
                if t == str(tenant_id) and e.status in ("posted", "reversed")]
