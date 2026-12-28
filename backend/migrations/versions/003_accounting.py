"""Accounting: chart, journals, ledger lines, periods, budgets"""
from __future__ import annotations
from alembic import op
import sqlalchemy as sa

revision = "003"
down_revision = '002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("accounts", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("code", sa.String(32), nullable=False), sa.Column("name", sa.String(200), nullable=False), sa.Column("kind", sa.String(20), nullable=False), sa.Column("currency", sa.String(3), nullable=False, server_default="SAR"), sa.UniqueConstraint("tenant_id", "code"))
    op.create_table("journal_entries", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("period", sa.String(7), nullable=False), sa.Column("memo", sa.Text()), sa.Column("source_key", sa.String(200), nullable=False), sa.Column("reverses_id", sa.String(36)), sa.UniqueConstraint("tenant_id", "source_key"))
    op.create_table("journal_lines", sa.Column("id", sa.String(36), primary_key=True), sa.Column("journal_id", sa.String(36), sa.ForeignKey("journal_entries.id"), nullable=False), sa.Column("account_id", sa.String(36), sa.ForeignKey("accounts.id"), nullable=False), sa.Column("debit", sa.Numeric(15, 2), nullable=False, server_default="0"), sa.Column("credit", sa.Numeric(15, 2), nullable=False, server_default="0"))
    op.create_table("accounting_periods", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("period", sa.String(7), nullable=False), sa.Column("status", sa.String(20), nullable=False, server_default="open"), sa.UniqueConstraint("tenant_id", "period"))
    op.create_table("budgets", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("account_id", sa.String(36), sa.ForeignKey("accounts.id")), sa.Column("period", sa.String(7), nullable=False), sa.Column("amount", sa.Numeric(15, 2), nullable=False))


def downgrade() -> None:
    op.drop_table("budgets")
    op.drop_table("accounting_periods")
    op.drop_table("journal_lines")
    op.drop_table("journal_entries")
    op.drop_table("accounts")
