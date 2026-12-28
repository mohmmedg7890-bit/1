"""Business: commercial, investment, people, procurement"""
from __future__ import annotations
from alembic import op
import sqlalchemy as sa

revision = "009"
down_revision = '008'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("campaigns", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("name", sa.String(200), nullable=False), sa.Column("spend", sa.Numeric(15, 2), nullable=False, server_default="0"), sa.Column("attributed_revenue", sa.Numeric(15, 2), nullable=False, server_default="0"))
    op.create_table("leads", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("name", sa.String(200), nullable=False), sa.Column("stage", sa.String(20), nullable=False, server_default="new"), sa.Column("value", sa.Numeric(15, 2), nullable=False, server_default="0"))
    op.create_table("employees", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("name", sa.String(200), nullable=False), sa.Column("department", sa.String(120)), sa.Column("basic_salary", sa.Numeric(15, 2), nullable=False), sa.Column("allowances", sa.Numeric(15, 2), nullable=False, server_default="0"))
    op.create_table("suppliers", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("name", sa.String(200), nullable=False), sa.Column("vat_number", sa.String(15)))
    op.create_table("purchase_orders", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("supplier_id", sa.String(36), sa.ForeignKey("suppliers.id"), nullable=False), sa.Column("status", sa.String(20), nullable=False, server_default="draft"), sa.Column("total", sa.Numeric(15, 2), nullable=False, server_default="0"))
    op.create_table("stock_movements", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("item", sa.String(120), nullable=False), sa.Column("qty_delta", sa.Numeric(15, 3), nullable=False), sa.Column("unit_cost", sa.Numeric(15, 2), nullable=False, server_default="0"))


def downgrade() -> None:
    op.drop_table("stock_movements")
    op.drop_table("purchase_orders")
    op.drop_table("suppliers")
    op.drop_table("employees")
    op.drop_table("leads")
    op.drop_table("campaigns")
