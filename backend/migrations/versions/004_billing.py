"""Billing: invoices, lines, credit notes, payments, refunds"""
from __future__ import annotations
from alembic import op
import sqlalchemy as sa

revision = "004"
down_revision = '003'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("invoices", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("number", sa.String(32), nullable=False), sa.Column("type", sa.String(20), nullable=False), sa.Column("status", sa.String(20), nullable=False, server_default="draft"), sa.Column("counterparty_name", sa.String(200)), sa.Column("counterparty_vat", sa.String(15)), sa.Column("net_amount", sa.Numeric(15, 2), nullable=False), sa.Column("vat_amount", sa.Numeric(15, 2), nullable=False), sa.Column("total_amount", sa.Numeric(15, 2), nullable=False), sa.Column("issue_date", sa.Date()), sa.UniqueConstraint("tenant_id", "number"))
    op.create_table("invoice_lines", sa.Column("id", sa.String(36), primary_key=True), sa.Column("invoice_id", sa.String(36), sa.ForeignKey("invoices.id"), nullable=False), sa.Column("description", sa.String(300), nullable=False), sa.Column("quantity", sa.Numeric(15, 2), nullable=False), sa.Column("unit_price", sa.Numeric(15, 2), nullable=False), sa.Column("tax_treatment", sa.String(20), nullable=False))
    op.create_table("payments", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("invoice_id", sa.String(36), sa.ForeignKey("invoices.id")), sa.Column("amount", sa.Numeric(15, 2), nullable=False), sa.Column("method", sa.String(20), nullable=False), sa.Column("paid_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()))
    op.create_table("refunds", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("payment_id", sa.String(36), sa.ForeignKey("payments.id"), nullable=False), sa.Column("amount", sa.Numeric(15, 2), nullable=False), sa.Column("reason", sa.Text()))


def downgrade() -> None:
    op.drop_table("refunds")
    op.drop_table("payments")
    op.drop_table("invoice_lines")
    op.drop_table("invoices")
