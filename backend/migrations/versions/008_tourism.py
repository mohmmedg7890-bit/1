"""Tourism: facilities, licences, classification, records, fee rules, archive"""
from __future__ import annotations
from alembic import op
import sqlalchemy as sa

revision = "008"
down_revision = '007'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("facilities", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("name", sa.String(200), nullable=False), sa.Column("category", sa.String(60), nullable=False), sa.Column("total_units", sa.Integer(), nullable=False, server_default="0"), sa.Column("city", sa.String(120)))
    op.create_table("licences", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("facility_id", sa.String(36), sa.ForeignKey("facilities.id"), nullable=False), sa.Column("licence_type", sa.String(80), nullable=False), sa.Column("expiry_date", sa.Date()), sa.Column("reference", sa.String(120)))
    op.create_table("tourism_records", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("facility_id", sa.String(36), sa.ForeignKey("facilities.id"), nullable=False), sa.Column("month", sa.String(7), nullable=False), sa.Column("accommodation_revenue", sa.Numeric(15, 2), nullable=False, server_default="0"), sa.Column("other_revenue", sa.Numeric(15, 2), nullable=False, server_default="0"), sa.Column("guest_nights", sa.Integer(), nullable=False, server_default="0"), sa.Column("available_unit_nights", sa.Integer(), nullable=False, server_default="0"), sa.UniqueConstraint("facility_id", "month"))
    op.create_table("fee_rules", sa.Column("id", sa.String(36), primary_key=True), sa.Column("facility_category", sa.String(60), nullable=False), sa.Column("basis", sa.String(40), nullable=False), sa.Column("params", sa.JSON(), nullable=False), sa.Column("source_ref", sa.String(300), nullable=False), sa.Column("approved", sa.Boolean(), nullable=False, server_default=sa.false()), sa.Column("effective_from", sa.Date()), sa.Column("effective_to", sa.Date()))
    op.create_table("archive_packages", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("facility_id", sa.String(36), sa.ForeignKey("facilities.id"), nullable=False), sa.Column("month", sa.String(7), nullable=False), sa.Column("version", sa.Integer(), nullable=False), sa.Column("fingerprint", sa.String(64), nullable=False), sa.Column("payload", sa.JSON(), nullable=False))
    op.create_table("official_receipts", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("domain", sa.String(60), nullable=False), sa.Column("reference_no", sa.String(120), nullable=False), sa.Column("submitted_by", sa.String(120)))


def downgrade() -> None:
    op.drop_table("official_receipts")
    op.drop_table("archive_packages")
    op.drop_table("fee_rules")
    op.drop_table("tourism_records")
    op.drop_table("licences")
    op.drop_table("facilities")
