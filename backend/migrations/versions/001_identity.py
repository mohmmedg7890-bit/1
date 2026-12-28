"""Identity: tenants, users, memberships, roles, sessions"""
from __future__ import annotations
from alembic import op
import sqlalchemy as sa

revision = "001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("tenants", sa.Column("id", sa.String(36), primary_key=True), sa.Column("name", sa.String(200), nullable=False), sa.Column("locale", sa.String(10), nullable=False, server_default="ar"), sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_table("users", sa.Column("id", sa.String(36), primary_key=True), sa.Column("email", sa.String(320), nullable=False, unique=True), sa.Column("password_hash", sa.String(255), nullable=False), sa.Column("mfa_secret_ref", sa.String(200)), sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()), sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_table("memberships", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False), sa.Column("role", sa.String(50), nullable=False))
    op.create_table("sessions", sa.Column("id", sa.String(36), primary_key=True), sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False), sa.Column("token_hash", sa.String(255), nullable=False, unique=True), sa.Column("expires_at", sa.TIMESTAMP(timezone=True), nullable=False), sa.Column("revoked_at", sa.TIMESTAMP(timezone=True)))
    op.create_table("service_accounts", sa.Column("id", sa.String(36), primary_key=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("name", sa.String(200), nullable=False), sa.Column("scopes", sa.JSON(), nullable=False))


def downgrade() -> None:
    op.drop_table("service_accounts")
    op.drop_table("sessions")
    op.drop_table("memberships")
    op.drop_table("users")
    op.drop_table("tenants")
