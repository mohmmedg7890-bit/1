"""Indexes and final constraints (hot paths, tenant composites)"""
from __future__ import annotations
from alembic import op
import sqlalchemy as sa

revision = "012"
down_revision = '011'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("ix_journal_lines_journal", "journal_lines", ["journal_id"])
    op.create_index("ix_reservations_tenant_dates", "reservations", ["tenant_id", "check_in", "check_out"])
    op.create_index("ix_invoices_tenant_status", "invoices", ["tenant_id", "status"])
    op.create_index("ix_tax_returns_tenant_period", "tax_returns", ["tenant_id", "period_start", "period_end"])
    op.create_index("ix_documents_tenant_sha", "documents", ["tenant_id", "sha256"])
    op.create_index("ix_audit_tenant_created", "audit_log", ["tenant_id", "created_at"])
    op.execute("ALTER TABLE journal_lines ADD CONSTRAINT chk_lines_balanced CHECK (debit >= 0 AND credit >= 0 AND NOT (debit > 0 AND credit > 0))")
    op.execute("ALTER TABLE rent_charges ADD CONSTRAINT chk_rent_paid_le_amount CHECK (paid_amount <= amount)")


def downgrade() -> None:
    op.execute("ALTER TABLE rent_charges DROP CONSTRAINT chk_rent_paid_le_amount")
    op.execute("ALTER TABLE journal_lines DROP CONSTRAINT chk_lines_balanced")
    op.drop_index("ix_audit_tenant_created", table_name="audit_log")
    op.drop_index("ix_documents_tenant_sha", table_name="documents")
    op.drop_index("ix_tax_returns_tenant_period", table_name="tax_returns")
    op.drop_index("ix_invoices_tenant_status", table_name="invoices")
    op.drop_index("ix_reservations_tenant_dates", table_name="reservations")
    op.drop_index("ix_journal_lines_journal", table_name="journal_lines")
