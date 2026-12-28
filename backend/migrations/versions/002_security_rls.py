"""Security: enable RLS skeleton + audit log (append-only)"""
from __future__ import annotations
from alembic import op
import sqlalchemy as sa

revision = "002"
down_revision = '001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("audit_log", sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True), sa.Column("tenant_id", sa.String(36), nullable=False, index=True), sa.Column("actor", sa.String(120), nullable=False), sa.Column("action", sa.String(120), nullable=False), sa.Column("entity", sa.String(120), nullable=False), sa.Column("entity_id", sa.String(120)), sa.Column("before", sa.JSON()), sa.Column("after", sa.JSON()), sa.Column("prev_hash", sa.String(64), nullable=False), sa.Column("entry_hash", sa.String(64), nullable=False), sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now(), nullable=False))
    op.execute("ALTER TABLE audit_log ENABLE ROW LEVEL SECURITY")
    op.execute("CREATE POLICY tenant_isolation ON audit_log USING (tenant_id = current_setting('app.tenant_id', true))")


def downgrade() -> None:
    op.execute("DROP POLICY tenant_isolation ON audit_log")
    op.execute("ALTER TABLE audit_log DISABLE ROW LEVEL SECURITY")
    op.drop_table("audit_log")
