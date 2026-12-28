"""Real estate: properties, units, leases, charges, deposits"""
from __future__ import annotations
from alembic import op
import sqlalchemy as sa

revision = "007"
down_revision = '006'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("properties", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("name", sa.String(200), nullable=False), sa.Column("owner_name", sa.String(200)), sa.Column("kind", sa.String(20), nullable=False, server_default="building"))
    op.create_table("property_units", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("property_id", sa.String(36), sa.ForeignKey("properties.id"), nullable=False), sa.Column("unit_code", sa.String(40), nullable=False), sa.Column("monthly_rent", sa.Numeric(15, 2), nullable=False), sa.UniqueConstraint("tenant_id", "unit_code"))
    op.create_table("leases", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("property_id", sa.String(36), sa.ForeignKey("properties.id"), nullable=False), sa.Column("unit_id", sa.String(36), sa.ForeignKey("property_units.id"), nullable=False), sa.Column("tenant_name", sa.String(200), nullable=False), sa.Column("start_date", sa.Date(), nullable=False), sa.Column("end_date", sa.Date(), nullable=False), sa.Column("monthly_rent", sa.Numeric(15, 2), nullable=False), sa.Column("status", sa.String(20), nullable=False, server_default="active"))
    op.create_table("rent_charges", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("lease_id", sa.String(36), sa.ForeignKey("leases.id"), nullable=False), sa.Column("due_date", sa.Date(), nullable=False), sa.Column("amount", sa.Numeric(15, 2), nullable=False), sa.Column("paid_amount", sa.Numeric(15, 2), nullable=False, server_default="0"))
    op.create_table("deposits", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("lease_id", sa.String(36), sa.ForeignKey("leases.id"), nullable=False), sa.Column("held_amount", sa.Numeric(15, 2), nullable=False), sa.Column("applied_amount", sa.Numeric(15, 2), nullable=False, server_default="0"), sa.Column("refunded_amount", sa.Numeric(15, 2), nullable=False, server_default="0"))


def downgrade() -> None:
    op.drop_table("deposits")
    op.drop_table("rent_charges")
    op.drop_table("leases")
    op.drop_table("property_units")
    op.drop_table("properties")
