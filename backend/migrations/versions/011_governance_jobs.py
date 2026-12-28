"""Governance + automation: approvals, snapshots, kill switch, jobs, dead letter"""
from __future__ import annotations
from alembic import op
import sqlalchemy as sa

revision = "011"
down_revision = '010'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("approvals", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("action", sa.String(80), nullable=False), sa.Column("maker", sa.String(120), nullable=False), sa.Column("checker", sa.String(120)), sa.Column("status", sa.String(20), nullable=False, server_default="pending"), sa.Column("snapshot_hash", sa.String(64), nullable=False), sa.Column("expires_at", sa.TIMESTAMP(timezone=True)))
    op.create_table("kill_switches", sa.Column("id", sa.String(36), primary_key=True), sa.Column("scope", sa.String(20), nullable=False), sa.Column("scope_ref", sa.String(120)), sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.create_table("automation_jobs", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("kind", sa.String(80), nullable=False), sa.Column("status", sa.String(20), nullable=False, server_default="queued"), sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"), sa.Column("last_error", sa.Text()))
    op.create_table("outbox_events", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("event_type", sa.String(80), nullable=False), sa.Column("payload", sa.JSON(), nullable=False), sa.Column("dispatched_at", sa.TIMESTAMP(timezone=True)))


def downgrade() -> None:
    op.drop_table("outbox_events")
    op.drop_table("automation_jobs")
    op.drop_table("kill_switches")
    op.drop_table("approvals")
