"""Hospitality: units, reservations (exclusion constraint), folios, night audit"""
from __future__ import annotations
from alembic import op
import sqlalchemy as sa

revision = "006"
down_revision = '005'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("room_types", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("name", sa.String(120), nullable=False), sa.Column("capacity", sa.Integer(), nullable=False, server_default="2"))
    op.create_table("room_units", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("room_type_id", sa.String(36), sa.ForeignKey("room_types.id")), sa.Column("room_number", sa.String(32), nullable=False), sa.Column("status", sa.String(20), nullable=False, server_default="available"), sa.UniqueConstraint("tenant_id", "room_number"))
    op.create_table("reservations", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("unit_id", sa.String(36), sa.ForeignKey("room_units.id"), nullable=False), sa.Column("guest_name", sa.String(200), nullable=False), sa.Column("check_in", sa.Date(), nullable=False), sa.Column("check_out", sa.Date(), nullable=False), sa.Column("nightly_rate", sa.Numeric(15, 2), nullable=False), sa.Column("status", sa.String(20), nullable=False, server_default="pending"), sa.Column("source", sa.String(30), nullable=False, server_default="direct"), sa.Column("external_ref", sa.String(120)), sa.UniqueConstraint("tenant_id", "source", "external_ref"))
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
    op.execute("ALTER TABLE reservations ADD CONSTRAINT no_overlap_booking EXCLUDE USING gist (unit_id WITH =, daterange(check_in, check_out, '[)') WITH &&) WHERE (status IN ('confirmed','in_house'))")
    op.create_table("folio_charges", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("reservation_id", sa.String(36), sa.ForeignKey("reservations.id"), nullable=False), sa.Column("description", sa.String(300), nullable=False), sa.Column("amount", sa.Numeric(15, 2), nullable=False), sa.Column("kind", sa.String(20), nullable=False), sa.Column("idem_key", sa.String(200), unique=True))
    op.create_table("housekeeping_tasks", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("unit_id", sa.String(36), sa.ForeignKey("room_units.id"), nullable=False), sa.Column("status", sa.String(20), nullable=False, server_default="pending"))
    op.create_table("maintenance_requests", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("unit_id", sa.String(36), sa.ForeignKey("room_units.id"), nullable=False), sa.Column("title", sa.String(200), nullable=False), sa.Column("status", sa.String(20), nullable=False, server_default="open"), sa.Column("blocks_unit", sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade() -> None:
    op.drop_table("maintenance_requests")
    op.drop_table("housekeeping_tasks")
    op.drop_table("folio_charges")
    op.execute("ALTER TABLE reservations DROP CONSTRAINT no_overlap_booking")
    op.drop_table("reservations")
    op.drop_table("room_units")
    op.drop_table("room_types")
