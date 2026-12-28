"""Taxation: taxpayers, rules, returns + versions, payments"""
from __future__ import annotations
from alembic import op
import sqlalchemy as sa

revision = "005"
down_revision = '004'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("taxpayers", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("vat_number", sa.String(15), nullable=False), sa.Column("filing_frequency", sa.String(20), nullable=False))
    op.create_table("tax_rules", sa.Column("id", sa.String(36), primary_key=True), sa.Column("code", sa.String(80), nullable=False), sa.Column("version", sa.String(20), nullable=False), sa.Column("effective_from", sa.Date(), nullable=False), sa.Column("effective_to", sa.Date()), sa.Column("params", sa.JSON(), nullable=False), sa.Column("source_ref", sa.String(300), nullable=False), sa.Column("approved", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.create_table("tax_returns", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("taxpayer_id", sa.String(36), sa.ForeignKey("taxpayers.id"), nullable=False), sa.Column("period_start", sa.Date(), nullable=False), sa.Column("period_end", sa.Date(), nullable=False), sa.Column("status", sa.String(30), nullable=False, server_default="draft"), sa.Column("net_vat_due", sa.Numeric(15, 2)))
    op.create_table("tax_return_versions", sa.Column("id", sa.String(36), primary_key=True), sa.Column("return_id", sa.String(36), sa.ForeignKey("tax_returns.id"), nullable=False), sa.Column("version", sa.Integer(), nullable=False), sa.Column("snapshot_hash", sa.String(64), nullable=False), sa.Column("payload", sa.JSON(), nullable=False))
    op.create_table("tax_payments", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("return_id", sa.String(36), sa.ForeignKey("tax_returns.id")), sa.Column("amount", sa.Numeric(15, 2), nullable=False), sa.Column("sADAD_number", sa.String(64), unique=True), sa.Column("paid_at", sa.TIMESTAMP(timezone=True)))


def downgrade() -> None:
    op.drop_table("tax_payments")
    op.drop_table("tax_return_versions")
    op.drop_table("tax_returns")
    op.drop_table("tax_rules")
    op.drop_table("taxpayers")
